"""Genel tarif motoru 4: Sentinel-2 + OpenStreetMap arazi kullanımı YAMA SINIFLANDIRMASI (02.12.2026).

Neden: OSM alan sınıfları (konut, sanayi, orman, çayır ...) 10 m görüntüde nesne bölütleme olarak öğretildiğinde
maske mAP50 %4-40'ta kaldı (sınırlar bulanık, OSM eksik). Aynı bilgi yama düzeyinde daha doğru sorulur: "bu 640 m'lik
yama hangi kullanım?". s2_osm pencereleri ve çokgen etiketleri aynen üretilir, çokgenler pencere ızgarasına
rasterleştirilir (etiketsiz piksel = 255) ve s2_yama.yamala ile yalnız tek sınıfın en az `saflik` oranını kapladığı,
%98'i etiketli yamalar alınır. Bölme s2_osm'deki gibi 4 km kümelerle (konum sızıntısı yok).
"""
from __future__ import annotations

import json
import time
from collections import Counter
from pathlib import Path

from tarifler import s2_osm, s2_yama
from tarifler.s2_osm import BOLUM_ORAN, KARO


class _Uretici:
    """s2_yama.yamala'nın beklediği arayüz: .meta (pencere kayıtları + _maske) ve .say."""
    def __init__(self, meta):
        self.meta, self.say = meta, Counter()


def _maske(etiket_dosyasi: Path, sinif_sayisi: int):
    import cv2
    import numpy as np
    m = np.full((KARO, KARO), 255, np.uint8)
    if not etiket_dosyasi.exists():
        return m
    for satir in etiket_dosyasi.read_text(encoding="utf-8").splitlines():
        p = satir.split()
        if len(p) < 7:
            continue
        s = int(p[0])
        if s >= sinif_sayisi:
            continue
        xy = (np.array(p[1:], float).reshape(-1, 2) * KARO).round().astype(np.int32)
        cv2.fillPoly(m, [xy], int(s))
    return m


def hazirla(tarif: dict, cikti: Path, pilot: int | None = None, is_parcacigi: int = 8, tohum: int = 1,
            sure_sn: int = 3 * 3600, log=print) -> dict:
    cikti = Path(cikti)
    seg = {**tarif, "gorev": "segment"}
    s2_osm.hazirla(seg, cikti, pilot=pilot, is_parcacigi=is_parcacigi, tohum=tohum, sure_sn=sure_sn, log=log)
    meta = [json.loads(s) for s in (cikti / "meta.jsonl").read_text(encoding="utf-8").splitlines() if s.strip()]
    n = len(tarif["siniflar"])
    for m in meta:
        m["_maske"] = _maske(cikti / "labels" / m["bolum"] / f"{m['gorseller'][0]}.txt", n)
    u = _Uretici(meta)
    say = s2_yama.yamala(tarif, u, cikti, log, pilot)
    siniflar = [s["ad"] for s in tarif["siniflar"]]
    kalan = [s for s in siniflar if s not in tarif.get("_dusen_siniflar", [])]
    bol_img, bol_pen, yil, mev = Counter(), Counter(), Counter(), Counter()
    sinif_bolum = {b: Counter() for b in BOLUM_ORAN}
    for (b, d), k in say.items():
        bol_img[b] += k
        sinif_bolum[b][siniflar[d]] += k
    for m in meta:
        bol_pen[m["bolum"]] += 1
        for t in m["tarihler"]:
            yil[t[:4]] += 1
        for t in m["mevsimler"]:
            mev[t] += 1
    with open(cikti / "meta.jsonl", "w", encoding="utf-8") as f:
        for m in sorted(meta, key=lambda m: m["konum_id"]):
            f.write(json.dumps({a: v for a, v in m.items() if a != "_maske"}, ensure_ascii=False) + "\n")
    (cikti / "data.yaml").write_text("path: .\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n"
                                     + "".join(f"  {i}: {s}\n" for i, s in enumerate(kalan)), encoding="utf-8")
    ozet = {
        "tarif": tarif["id"], "siniflar": kalan, "dusen_siniflar": tarif.get("_dusen_siniflar", []),
        "goruntu_bolum": dict(bol_img), "goruntu_toplam": sum(bol_img.values()),
        "pencere_bolum": dict(bol_pen), "pencere_toplam": sum(bol_pen.values()),
        "etiket_satiri_bolum_sinif": {b: dict(c) for b, c in sinif_bolum.items()},
        "goruntu_sayisi_sinifi_iceren": {b: dict(c) for b, c in sinif_bolum.items()},
        "yil_dagilimi": dict(sorted(yil.items())), "mevsim_dagilimi": dict(mev),
        "kaynak_satiri": f"Etiket: OpenStreetMap ({tarif.get('osm_kaynak_metni', 'Geofabrik Türkiye dökümü')}) çokgenleri",
        "atlanan_ve_sayaclar": dict(u.say), "uretim_zamani": time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime()),
    }
    (cikti / "ozet.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"bitti: {ozet['goruntu_toplam']} yama, {ozet['pencere_toplam']} pencere, sınıf/bölüm {ozet['etiket_satiri_bolum_sinif']}")
    return ozet


def _n(x) -> str:
    return f"{int(x):,}".replace(",", ".")


def yontem_metni(tarif: dict, ozet: dict) -> str:
    y = tarif["yama"]
    return f"""1. Konumlar ve görüntü: OpenStreetMap ({tarif.get('osm_kaynak_metni', 'Geofabrik Türkiye dökümü')}) çokgenlerinin çevresinde, sınıf başına dengeli 224x224 px'lik (10 m, 2,24 km) Sentinel-2 L2A pencereleri (Microsoft Planetary Computer `sentinel-2-l2a`). SCL ile bulut/gölge en çok %3; kış dışında farklı mevsimlerden en çok 3 **gerçek** tarih.
2. Etiket: penceredeki OSM çokgenleri pencere ızgarasına rasterleştirildi; hiçbir çokgenin kapsamadığı piksel etiketsiz sayıldı.
3. Yama: her pencereden 3x3 düzende 64x64 px'lik (640 m) yamalar kesildi; **yalnız en az %98'i etiketli ve tek bir sınıfın en az %{int(y['saflik'] * 100)}'ını kapladığı yamalar** alındı, yama o sınıfın örneğidir.
4. Denge: sınıf başına en çok {_n(y['sinif_tavani'])} yama (bölüm oranında); sınıf içinde neredeyse aynı yamalar (dHash farkı 6 bit ya da daha az) elendi. Eğitim bölümünde {y.get('en_az_sinif', 150)}'den az yaması kalan sınıflar çıkarıldı{(': ' + ', '.join(ozet.get('dusen_siniflar') or [])) if ozet.get('dusen_siniflar') else ''}.
5. Bölme: birbirine 4 km'den yakın pencereler tek kümede; bir kümenin bütün tarih ve yamaları aynı bölümde (konum sızıntısı yok), yaklaşık 70/20/10, sabit tohum.
OSM arazi kullanımı çokgenleri eksik ve kaba çizilmiş olabilir; saf yama koşulu bu hatayı azaltır ama sıfırlamaz."""


def tarif_olustur(id, ad, aciklama, siniflar, model_adi, sinirlar, yama, hedef_pencere=1400, epok=40) -> dict:
    t = s2_osm.tarif_olustur(id=id, ad=ad, aciklama=aciklama, siniflar=siniflar, model_adi=model_adi,
                             sinirlar=sinirlar, hedef_pencere=hedef_pencere)
    t.update(gorev="classify", mimari="yolo11s-cls", imgsz=64, epok=epok, yama=yama, yontem=yontem_metni,
             readme=s2_yama.set_readme)
    t["kaynaklar"] = t["kaynaklar"] + [{"ad": "Natural Earth 1:50m ülke sınırları", "url": "https://www.naturalearthdata.com/",
                                        "lisans": "kamu malı"}]
    return t
