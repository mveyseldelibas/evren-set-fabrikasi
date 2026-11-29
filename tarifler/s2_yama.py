"""Genel tarif motoru 3: Sentinel-2 L2A yama SINIFLANDIRMASI (EuroSAT tarzı) + raster etiket haritası.

s2_raster ile aynı pencereleri (224x224 px, 10 m) kurar, sonra her pencereden 3x3 düzende 64x64 px'lik (640 m) yamalar keser.
Yalnız etiket haritasında tek bir sınıfın en az `saflik` oranını kapladığı yamalar alınır; yama o sınıfın görüntüsüdür.
Bir konumun bütün tarih ve yamaları aynı bölümdedir (s2_osm.kumele_ve_bol: 4 km kümeleri, konum sızıntısı yok).
Çıktı ImageFolder: images/<bolum>/<sinif>/<ad>.jpg (fabrika classify ZIP'i bu düzeni yükler).
"""
from __future__ import annotations

import json
import random
import shutil
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tarifler import s2_osm, s2_raster
from tarifler.s2_osm import BOLUM_ORAN, KARO, PENCERE_M, kumele_ve_bol

YAMA = 64
OFSET = (8, 80, 152)          # 224 içinde 3x3, aralarında 8 px boşluk (komşu yamalar üst üste binmez)


class YamaUretici(s2_raster.RasterUretici):
    def __init__(self, tarif, cikti, tohum, log=print):
        super().__init__(tarif, cikti, tohum, log)
        self.maske_sakla = True
        self.maskeler = {}

    def isle(self, w):
        from pyproj import Transformer
        k = super().isle(w)
        if not k:
            return k
        cx, cy = Transformer.from_crs(4326, k["epsg"], always_xy=True).transform(w["lon"], w["lat"])
        x0 = float(round((cx - PENCERE_M / 2) / 20) * 20)
        y0 = float(round((cy - PENCERE_M / 2) / 20) * 20)
        with self.kilit:
            k["_maske"] = self.maskeler.pop((k["epsg"], (x0, y0, x0 + PENCERE_M, y0 + PENCERE_M)), None)
        return k


def yamala(tarif: dict, u: YamaUretici, cikti: Path, log=print, pilot=None) -> Counter:
    """Pencere görüntülerinden saf yamaları keser, sınıf başına tavanla dengeler, ImageFolder'a yazar."""
    import cv2
    import numpy as np
    y = tarif["yama"]
    siniflar = [s["ad"] for s in tarif["siniflar"]]
    aday = []                                   # (bolum, sinif, konum_id, kaynak_jpg, ofset_x, ofset_y, ad)
    for m in u.meta:
        mk = m.get("_maske")
        if mk is None:
            continue
        for oy in OFSET:
            for ox in OFSET:
                p = mk[oy:oy + YAMA, ox:ox + YAMA]
                gecerli = p[p != 255]
                if gecerli.size < YAMA * YAMA * 0.98:
                    continue
                d, n = Counter(gecerli.tolist()).most_common(1)[0]
                if n / gecerli.size < y["saflik"] or d >= len(siniflar):
                    continue
                for ad in m["gorseller"]:
                    aday.append((m["bolum"], int(d), m["konum_id"], ad, ox, oy))
    rng = random.Random(f"yama:{tarif['id']}")
    rng.shuffle(aday)
    tavan = {b: int(y["sinif_tavani"] * BOLUM_ORAN[b]) for b in BOLUM_ORAN}
    say = Counter()
    for b in BOLUM_ORAN:
        for s in siniflar:
            (cikti / "_yama" / b / s).mkdir(parents=True, exist_ok=True)
    yazilan, ozetler = [], {}
    for b, d, kid, ad, ox, oy in aday:
        if say[(b, d)] >= tavan[b]:
            continue
        img = cv2.imread(str(cikti / "images" / b / f"{ad}.jpg"))
        if img is None:
            continue
        yama = img[oy:oy + YAMA, ox:ox + YAMA]
        if float((yama.max(axis=2) < 8).mean()) > 0.01:     # boş/kara piksel
            continue
        if float((yama.min(axis=2) > 235).mean()) > 0.3:     # doymuş beyaz (tuz gölü, pus): sınıf görüntüden okunamaz
            u.say["yama_doymus"] += 1
            continue
        # platform neredeyse aynı görüntüleri eliyor (ör. tek renk su): sınıf içinde dHash farkı <= 6 bit olanı alma
        gri = cv2.resize(cv2.cvtColor(yama, cv2.COLOR_BGR2GRAY), (9, 8), interpolation=cv2.INTER_AREA)
        h = np.packbits((gri[:, 1:] > gri[:, :-1]).reshape(-1))
        onceki = ozetler.setdefault(d, [])
        if onceki and int(np.unpackbits(np.bitwise_xor(np.stack(onceki), h), axis=1).sum(axis=1).min()) <= 6:
            u.say["yama_benzer"] += 1
            continue
        onceki.append(h)
        hedef = cikti / "_yama" / b / siniflar[d] / f"{ad}_y{ox:03d}{oy:03d}.jpg"
        cv2.imwrite(str(hedef), yama, [cv2.IMWRITE_JPEG_QUALITY, 95])
        say[(b, d)] += 1
        yazilan.append((b, d, kid))
    # az örnekli sınıfı çıkar: eğitimde en az `en_az_sinif` yaması olmalı
    en_az = 1 if pilot else y.get("en_az_sinif", 150)
    dusur = {d for d in range(len(siniflar)) if say[("train", d)] < en_az}
    for d in dusur:
        log(f"sınıf düşürüldü (az örnek): {siniflar[d]} train={say[('train', d)]}")
        for b in BOLUM_ORAN:
            shutil.rmtree(cikti / "_yama" / b / siniflar[d], ignore_errors=True)
            say.pop((b, d), None)
    # pencere görüntülerini kaldır, yamaları images/ yerine koy
    shutil.rmtree(cikti / "images", ignore_errors=True)
    shutil.rmtree(cikti / "labels", ignore_errors=True)
    (cikti / "_yama").rename(cikti / "images")
    tarif["_dusen_siniflar"] = sorted(siniflar[d] for d in dusur)
    return say


def hazirla(tarif: dict, cikti: Path, pilot: int | None = None, is_parcacigi: int = 8, tohum: int = 1,
            sure_sn: int = 3 * 3600, log=print) -> dict:
    cikti = Path(cikti)
    for b in BOLUM_ORAN:
        (cikti / "images" / b).mkdir(parents=True, exist_ok=True)
        (cikti / "labels" / b).mkdir(parents=True, exist_ok=True)
    sinir = s2_raster.turkiye_siniri(Path(__file__).resolve().parent.parent / "veri" / "onbellek" / "turkiye_ne50m.json")
    hedef = tarif.get("hedef_pencere", 900)
    aday = max(pilot * 4, 40) if pilot else int(hedef * tarif["raster"].get("aday_carpani", 2.2))
    planla = s2_raster.hedefli_konumlar if tarif["raster"].get("hedefli") else (lambda t, s, a, h, log: s2_raster.konum_planla(s, a, h))
    penceler = kumele_ve_bol(planla(tarif, sinir, aday, tohum, log), tohum)
    if pilot:
        random.Random("pilot").shuffle(penceler)
    log(f"aday konum: {len(penceler)} (hedef pencere {hedef if not pilot else pilot})")
    u = YamaUretici(tarif, cikti, tohum, log)
    son = pilot or hedef
    t0 = time.time()
    try:
        with ThreadPoolExecutor(max_workers=is_parcacigi) as ex:
            for b in range(0, len(penceler), is_parcacigi * 4):
                if u.say["yazilan_pencere"] >= son or time.time() - t0 > sure_sn:
                    break
                list(ex.map(u.isle, penceler[b:b + is_parcacigi * 4]))
                log(f"  {min(b + is_parcacigi * 4, len(penceler))}/{len(penceler)} aday | {dict(u.say)} | {time.time() - t0:.0f} sn")
    finally:
        u.kaynak.kapat()
    say = yamala(tarif, u, cikti, log, pilot)
    siniflar = [s["ad"] for s in tarif["siniflar"]]
    bol_img, bol_pen, yil, mev = Counter(), Counter(), Counter(), Counter()
    sinif_bolum = {b: Counter() for b in BOLUM_ORAN}
    for (b, d), n in say.items():
        bol_img[b] += n
        sinif_bolum[b][siniflar[d]] += n
    for m in u.meta:
        bol_pen[m["bolum"]] += 1
        for t in m["tarihler"]:
            yil[t[:4]] += 1
        for t in m["mevsimler"]:
            mev[t] += 1
    with open(cikti / "meta.jsonl", "w", encoding="utf-8") as f:
        for m in sorted(u.meta, key=lambda m: m["konum_id"]):
            f.write(json.dumps({a: v for a, v in m.items() if a != "_maske"}, ensure_ascii=False) + "\n")
    kalan = [s for s in siniflar if s not in tarif.get("_dusen_siniflar", [])]
    (cikti / "data.yaml").write_text("path: .\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n"
                                     + "".join(f"  {i}: {s}\n" for i, s in enumerate(kalan)), encoding="utf-8")
    ozet = {
        "tarif": tarif["id"], "siniflar": [s for s in siniflar if s not in tarif.get("_dusen_siniflar", [])],
        "dusen_siniflar": tarif.get("_dusen_siniflar", []),
        "goruntu_bolum": dict(bol_img), "goruntu_toplam": sum(bol_img.values()),
        "pencere_bolum": dict(bol_pen), "pencere_toplam": sum(bol_pen.values()),
        "etiket_satiri_bolum_sinif": {b: dict(c) for b, c in sinif_bolum.items()},
        "goruntu_sayisi_sinifi_iceren": {b: dict(c) for b, c in sinif_bolum.items()},
        "yil_dagilimi": dict(sorted(yil.items())), "mevsim_dagilimi": dict(mev),
        "kaynak_satiri": tarif["raster"]["kaynak_satiri"],
        "atlanan_ve_sayaclar": dict(u.say), "uretim_zamani": time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime()),
    }
    (cikti / "ozet.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"bitti: {ozet['goruntu_toplam']} yama, {ozet['pencere_toplam']} pencere, sınıf/bölüm {ozet['etiket_satiri_bolum_sinif']}")
    return ozet


def _n(x) -> str:
    return f"{int(x):,}".replace(",", ".")


def yontem_metni(tarif: dict, ozet: dict) -> str:
    r, y = tarif["raster"], tarif["yama"]
    return f"""1. Konumlar: etiket haritasının yaklaşık 250 m'lik kaba önizlemesinde her sınıfın pikselleri bulundu; Türkiye sınırı (Natural Earth 1:50m, kamu malı) içinden sınıf başına dengeli (en seyrek sınıf önce), merkezleri birbirine en az 1,5 km uzak 224x224 px'lik (10 m, 2,24 km) pencereler seçildi.
2. Görüntü: Microsoft Planetary Computer `sentinel-2-l2a`, yalnız {r.get('goruntu_yili', r['yil'])} yılı. SCL ile bulut/gölge en çok %3, kar en çok %5, boş piksel en çok %0,5. Kış dışında farklı mevsimlerden en çok 3 **gerçek** tarih (aralarında en az 20 gün). Kırmızı-yeşil-mavi bantlar 0-3500 yansıtımdan 0-255'e ölçeklendi (gama 0,9).
3. Etiket: {r['kaynak_adi']} haritası pencerenin Sentinel-2 ızgarasına en yakın komşu ile yeniden örneklendi ve 3x3 medyan süzgeçten geçirildi. Her pencereden 3x3 düzende {YAMA}x{YAMA} px'lik (640 m) yamalar kesildi; **yalnız tek bir sınıfın en az %{int(y['saflik'] * 100)}'ını kapladığı yamalar** alındı, yama o sınıfın örneğidir.
4. Denge: sınıf başına en çok {_n(y['sinif_tavani'])} yama (bölüm oranında). Eğitim bölümünde {y.get('en_az_sinif', 150)}'den az yaması kalan sınıflar çıkarıldı{(': ' + ', '.join(ozet.get('dusen_siniflar') or [])) if ozet.get('dusen_siniflar') else ''}.
5. Bölme: birbirine 4 km'den yakın pencereler tek kümede; bir kümenin bütün tarih ve yamaları aynı bölümde (konum sızıntısı yok), yaklaşık 70/20/10 (train/val/test), sabit tohum.
{r.get('dogruluk_notu', '')}"""


def set_readme(tarif: dict, ozet: dict, yontem: str) -> str:
    kaynaklar = "".join(f"- {k['ad']}: {k['url']} ({k['lisans']})\n" for k in tarif["kaynaklar"])
    tanim = {s["ad"]: s.get("tanim", "") for s in tarif["siniflar"]}
    e = ozet["etiket_satiri_bolum_sinif"]
    tablo = "".join(f"| `{s}` | {tanim.get(s, '')} | " + " | ".join(_n(e.get(b, {}).get(s, 0)) for b in ("train", "val", "test")) + " |\n"
                    for s in ozet["siniflar"])
    sinirlar = "".join(f"- {x}\n" for x in tarif["sinirlar"])
    g = ozet["goruntu_bolum"]
    return f"""# {tarif['ad']}

{tarif['aciklama']}

## İçerik

- **{_n(ozet['goruntu_toplam'])} gerçek görüntü yaması** ({YAMA}x{YAMA} px, 10 m, 640 m), {_n(ozet['pencere_toplam'])} ayrı konumdan. Bir konumdan farklı mevsimlerde en çok 3 Sentinel-2 geçişi.
- Etiket türü: **görüntü sınıflandırma** (yama başına tek sınıf). Biçim: RGB JPEG, klasör = sınıf.
- Bölümler: eğitim {_n(g.get('train', 0))}, doğrulama {_n(g.get('val', 0))}, test {_n(g.get('test', 0))}.
- Mevsim dağılımı: {ozet['mevsim_dagilimi']}. Yıl dağılımı: {ozet['yil_dagilimi']}.
- {ozet['kaynak_satiri']}.

| Sınıf | Tanım | Eğitim | Doğrulama | Test |
|---|---|--:|--:|--:|
{tablo}
## Yöntem

{yontem}

## Sınırlar

{sinirlar}- Tuz Gölü gibi aşırı parlak (doymuş beyaz) yamalar, sınıf görüntüden okunamadığı için çıkarıldı.
- Yalnız saf yamalar alındığı için karışık arazi (kent kenarı, tarla-orman sınırı) sette az temsil edilir; gerçek kullanımda karışık yamalarda doğruluk düşer.
- Bu bir tarama veri setidir; resmî arazi kullanım kararı için tek başına kullanılmamalıdır.

## Veri kaynakları, lisans ve atıf

- Veri seti lisansı: **{tarif['lisans_gorunen']}**.
{kaynaklar}- Görüntü atfı: **Contains modified Copernicus Sentinel data {min(ozet['yil_dagilimi'], default='')}**.
- Üretim kodu (MIT): set fabrikası deposu, tarif kodu `{tarif['id']}`.
"""


def tarif_olustur(id, ad, aciklama, siniflar, model_adi, sinirlar, raster, yama, kaynaklar, lisans, lisans_gorunen,
                  hedef_pencere=900, imgsz=64, epok=40) -> dict:
    return {
        "id": id, "ad": ad, "aciklama": aciklama, "gorev": "classify", "siniflar": siniflar,
        "kaynaklar": kaynaklar + [
            {"ad": "Copernicus Sentinel-2 L2A (Microsoft Planetary Computer)", "url": "https://planetarycomputer.microsoft.com/dataset/sentinel-2-l2a", "lisans": "Copernicus açık veri koşulları (CC-BY-4.0 ile uyumlu)"},
            {"ad": "Natural Earth 1:50m ülke sınırları", "url": "https://www.naturalearthdata.com/", "lisans": "kamu malı"},
        ],
        "lisans": lisans, "lisans_gorunen": lisans_gorunen, "mimari": "yolo11s-cls", "imgsz": imgsz, "epok": epok,
        "model_adi": model_adi, "sinirlar": sinirlar, "hedef_pencere": hedef_pencere, "raster": raster, "yama": yama,
        "yontem": yontem_metni, "readme": set_readme, "bolge_metni": "Türkiye",
    }
