"""Genel tarif motoru 4: NAIP hava fotoğrafı (ABD, 0,6 m, kamu malı) + OpenStreetMap çokgenleri, YOLO segmentasyon.

Sentinel-2 motorundan (s2_osm) farkı:
  - Görüntü: Microsoft Planetary Computer `naip` (RGB, ~0,6 m). Pencere 640x640 px (~384 m). Konum başına TEK tarih
    (en yeni NAIP geçişi; NAIP bir eyaleti 2-3 yılda bir çeker).
  - Konumlar tarifin `bolgeler` listesindeki ABD eyaletlerinin Geofabrik dökümlerinden (osm_cikar.bolge_pbf).
Pencere planlama, kümeleme ve bölme s2_osm ile aynıdır (birbirine 4 km'den yakın pencereler aynı bölümde).
"""
from __future__ import annotations

import json
import math
import random
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tarifler import s2_osm
from tarifler.s2_osm import BOLUM_ORAN, kumele_ve_bol, mevsim, ozet_yaz

KARO = 640
PX_M = 0.6
PENCERE_M = KARO * PX_M
KOLEKSIYON = "naip"
DONEM = "2019-01-01/2024-12-31"


class NaipUretici:
    def __init__(self, tarif, cokgenler, cikti: Path, tohum, log=print):
        import pystac_client
        import shapely
        self.tarif, self.cikti, self.tohum, self.log = tarif, Path(cikti), tohum, log
        self.siniflar = tarif["siniflar"]
        self.cokgenler = cokgenler
        self.agac = shapely.STRtree([c["geom"] for c in cokgenler])
        self.istemci = pystac_client.Client.open(s2_osm.STAC_URL)
        self.kilit = threading.Lock()
        self.say = Counter()
        self.meta = []

    def _ogeler(self, lon, lat):
        def f():
            return list(self.istemci.search(collections=[KOLEKSIYON], intersects={"type": "Point", "coordinates": [lon, lat]},
                                            datetime=DONEM, limit=20).items_as_dicts())
        o = s2_osm.yeniden_dene(f)
        o.sort(key=lambda x: x["properties"].get("datetime") or "", reverse=True)
        return o

    def _oku(self, href, sinirlar):
        import numpy as np
        import planetary_computer
        import rasterio
        from rasterio.enums import Resampling
        from rasterio.windows import from_bounds

        def f():
            with rasterio.open(planetary_computer.sign(href)) as ds:
                w = from_bounds(*sinirlar, transform=ds.transform)
                return ds.read([1, 2, 3], window=w, out_shape=(3, KARO, KARO), boundless=True, fill_value=0,
                               resampling=Resampling.bilinear)
        a = s2_osm.yeniden_dene(f)
        return np.transpose(a, (1, 2, 0)).astype(np.uint8)

    def _etiket(self, epsg, sinirlar):
        import numpy as np
        import shapely
        from pyproj import Transformer
        from shapely.geometry import box
        x0, y0, x1, y1 = sinirlar
        geri = Transformer.from_crs(epsg, 4326, always_xy=True)
        ileri = Transformer.from_crs(4326, epsg, always_xy=True)
        lo = [geri.transform(x, y) for x in (x0, x1) for y in (y0, y1)]
        kutu84 = box(min(a for a, _ in lo), min(b for _, b in lo), max(a for a, _ in lo), max(b for _, b in lo))
        kutu = box(x0, y0, x1, y1)
        satir, piksel = [], Counter()
        for i in self.agac.query(kutu84):
            c = self.cokgenler[int(i)]
            g = shapely.transform(c["geom"], lambda a: np.column_stack(ileri.transform(a[:, 0], a[:, 1])))
            g = g.intersection(kutu)
            if g.is_empty:
                continue
            parcalar = list(getattr(g, "geoms", [g]))
            for p in parcalar:
                if p.geom_type != "Polygon" or p.area / (PX_M * PX_M) < 30:
                    continue
                p = p.simplify(PX_M * 0.75)
                xy = [((x - x0) / PENCERE_M, (y1 - y) / PENCERE_M) for x, y in p.exterior.coords[:-1]]
                if len(xy) < 3:
                    continue
                satir.append(f"{c['sinif']} " + " ".join(f"{min(max(a, 0), 1):.5f} {min(max(b, 0), 1):.5f}" for a, b in xy))
                piksel[c["sinif"]] += int(p.area / (PX_M * PX_M))
        return satir, piksel

    def isle(self, w):
        import cv2
        import shapely
        from pyproj import Transformer
        try:
            dlat = PENCERE_M / 2 / 111320.0
            dlon = dlat / max(0.2, abs(math.cos(math.radians(w["lat"]))))
            ayak = shapely.box(w["lon"] - dlon, w["lat"] - dlat, w["lon"] + dlon, w["lat"] + dlat)
            oge = next((o for o in self._ogeler(w["lon"], w["lat"]) if shapely.geometry.shape(o["geometry"]).contains(ayak)), None)
            if not oge:
                self.say["naip_yok"] += 1
                return None
            p = oge["properties"]
            epsg = p.get("proj:epsg") or int(str(p.get("proj:code", "EPSG:0")).split(":")[1])
            cx, cy = Transformer.from_crs(4326, epsg, always_xy=True).transform(w["lon"], w["lat"])
            sinirlar = (cx - PENCERE_M / 2, cy - PENCERE_M / 2, cx + PENCERE_M / 2, cy + PENCERE_M / 2)
            img = self._oku(oge["assets"]["image"]["href"], sinirlar)
            if float((img.max(axis=2) == 0).mean()) > 0.01:
                self.say["bos_piksel"] += 1
                return None
            satir, piksel = self._etiket(epsg, sinirlar)
            if not satir:
                self.say["etiket_yok"] += 1
                return None
            b = w["bolum"]
            ad = f"{b}__{w['konum_id']}"
            cv2.imwrite(str(self.cikti / "images" / b / f"{ad}.jpg"), cv2.cvtColor(img, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 92])
            (self.cikti / "labels" / b / f"{ad}.txt").write_text("\n".join(satir) + "\n", encoding="utf-8")
            tarih = (p.get("datetime") or "")[:10]
            kayit = {"konum_id": w["konum_id"], "bolum": b, "lon": round(w["lon"], 5), "lat": round(w["lat"], 5), "epsg": epsg,
                     "sinif_piksel": {self.siniflar[k]["ad"]: v for k, v in piksel.items()},
                     "etiket_satiri": [int(s.split()[0]) for s in satir], "tarihler": [tarih], "mevsimler": [mevsim(tarih)],
                     "sahneler": [oge["id"]], "gorseller": [ad]}
            with self.kilit:
                self.meta.append(kayit)
                self.say["yazilan_pencere"] += 1
                self.say["goruntu"] += 1
            return kayit
        except Exception as e:
            self.say["hata:" + type(e).__name__] += 1
            return None


def hazirla(tarif: dict, cikti: Path, pilot: int | None = None, is_parcacigi: int = 8, tohum: int = 1,
            sure_sn: int = 3 * 3600, log=print) -> dict:
    """ABD için eş alanlı silindirik projeksiyon (30°K'de gerçek ölçek): alan süzgeci, pencere aralığı ve 4 km kümeleri
    doğru olsun. Aynı süreçte sonra kurulan Türkiye tarifleri etkilenmesin diye iş bitince eski değere döner."""
    from tarifler import osm_cikar
    eski = osm_cikar.ALAN_PROJ
    osm_cikar.ALAN_PROJ = "+proj=cea +lon_0=-90 +lat_ts=30 +datum=WGS84 +units=m +no_defs"
    try:
        return _hazirla(tarif, cikti, pilot, is_parcacigi, tohum, sure_sn, log)
    finally:
        osm_cikar.ALAN_PROJ = eski


def _hazirla(tarif, cikti, pilot, is_parcacigi, tohum, sure_sn, log) -> dict:
    from tarifler import osm_cikar
    cikti = Path(cikti)
    for b in BOLUM_ORAN:
        (cikti / "images" / b).mkdir(parents=True, exist_ok=True)
        (cikti / "labels" / b).mkdir(parents=True, exist_ok=True)
    cokgenler, pbf_bilgi = osm_cikar.cikar_onbellekli(tarif["id"], tarif["siniflar"], cikti / "_osm", log, tarif.get("bolgeler"))
    sayim = Counter(tarif["siniflar"][c["sinif"]]["ad"] for c in cokgenler)
    log(f"OSM kullanılabilir çokgen: {dict(sayim)}")
    hedef = tarif.get("hedef_pencere", 1200)
    penceler = s2_osm.pencere_planla(cokgenler, tarif["siniflar"], hedef if not pilot else max(pilot * 4, 40), tohum,
                                     tarif.get("sinif_tavani"), log)
    penceler = kumele_ve_bol(penceler, tohum)
    if pilot:
        random.Random("pilot").shuffle(penceler)
        penceler = penceler[:pilot * 2]
    log(f"işlenecek pencere: {len(penceler)}")
    u = NaipUretici(tarif, cokgenler, cikti, tohum, log)
    son, t0 = pilot or hedef, time.time()
    with ThreadPoolExecutor(max_workers=is_parcacigi) as ex:
        for b in range(0, len(penceler), is_parcacigi * 4):
            if u.say["yazilan_pencere"] >= son or time.time() - t0 > sure_sn:
                break
            list(ex.map(u.isle, penceler[b:b + is_parcacigi * 4]))
            log(f"  {min(b + is_parcacigi * 4, len(penceler))}/{len(penceler)} | {dict(u.say)} | {time.time() - t0:.0f} sn")
    ozet = ozet_yaz(tarif, u, sayim, pbf_bilgi, cikti)
    log(f"bitti: {ozet['goruntu_toplam']} görüntü")
    return ozet


def _n(x) -> str:
    return f"{int(x):,}".replace(",", ".")


def yontem_metni(tarif: dict, ozet: dict) -> str:
    return f"""1. Konum adayları: OpenStreetMap ({tarif['osm_kaynak_metni']}, {ozet['osm_dokum_tarihi']}) içinden aşağıdaki etiket kurallarına uyan çokgenler; çok küçük ve çok büyük olanlar elendi, askerî ve hassas nesneler dışlandı.
2. Görüntü: USDA NAIP hava fotoğrafı (Microsoft Planetary Computer `naip`, 2019-2024), yaklaşık 0,6 m. Her konum için en yeni NAIP geçişinden 640x640 px'lik (~384 m) bir pencere; boş piksel en çok %1.
3. Etiket: penceredeki bütün sınıf çokgenleri görüntünün koordinat sistemine dönüştürülüp pencereye kırpıldı; 30 pikselden küçük parçalar atıldı, dış sınır YOLO çokgeni olarak yazıldı (iç boşluklar korunmaz).
4. Bölme: birbirine 4 km'den yakın pencereler tek kümede; bir kümenin bütün pencereleri aynı bölümde, yaklaşık 70/20/10, sabit tohum."""


def set_readme(tarif: dict, ozet: dict, yontem: str) -> str:
    kaynaklar = "".join(f"- {k['ad']}: {k['url']} ({k['lisans']})\n" for k in tarif["kaynaklar"])
    kurallar = "".join(f"- `{s['ad']}`: " + " veya ".join("+".join(f"{k}={v}" for k, v in kr.items()) for kr in s["kurallar"]) + "\n"
                       for s in tarif["siniflar"])
    g = ozet["goruntu_bolum"]
    e = ozet["etiket_satiri_bolum_sinif"]
    tablo = "".join(f"| `{s['ad']}` | " + " | ".join(_n(e.get(b, {}).get(s["ad"], 0)) for b in ("train", "val", "test")) + " |\n"
                    for s in tarif["siniflar"])
    sinirlar = "".join(f"- {x}\n" for x in tarif["sinirlar"])
    return f"""# {tarif['ad']}

{tarif['aciklama']}

## İçerik

- **{_n(ozet['goruntu_toplam'])} gerçek hava fotoğrafı penceresi** (640x640 px, ~0,6 m, ~384 m), her biri ayrı konum. Etiket türü: çokgen (YOLO segmentasyon). Biçim: RGB JPEG.
- Bölümler: eğitim {_n(g.get('train', 0))}, doğrulama {_n(g.get('val', 0))}, test {_n(g.get('test', 0))}. Bölgeler: {tarif['bolge_metni']}. Görüntü yılları: {ozet['yil_dagilimi']}.

| Sınıf | Eğitim çokgeni | Doğrulama | Test |
|---|--:|--:|--:|
{tablo}
Sınıf kuralları (OpenStreetMap etiketleri):

{kurallar}
## Yöntem

{yontem}

## Sınırlar

{sinirlar}- **OpenStreetMap etiketleri eksiktir.** Çizilmemiş bir nesne arka plan görünür; modelin yanlış alarmı olduğundan kötü ölçülebilir.
- OSM çokgeni ile hava fotoğrafı arasında birkaç metre kayma olabilir.
- Görüntüler ABD'dendir; başka ülkede (ör. Türkiye) kullanmadan önce yerel örneklerle sınanmalıdır.

## Veri kaynakları, lisans ve atıf

- Veri seti lisansı: **{tarif['lisans_gorunen']}**.
{kaynaklar}- Etiket atfı: © OpenStreetMap katkıcıları (ODbL 1.0). Bu veri seti OSM'den türetilmiş bir veri tabanıdır; aynı lisansla paylaşılır.
- Üretim kodu (MIT): set fabrikası deposu, tarif kodu `{tarif['id']}`.
"""


def tarif_olustur(id, ad, aciklama, siniflar, model_adi, sinirlar, bolgeler, hedef_pencere=1200, imgsz=640, epok=50) -> dict:
    t = s2_osm.tarif_olustur(id=id, ad=ad, aciklama=aciklama, siniflar=siniflar, model_adi=model_adi, sinirlar=sinirlar,
                             hedef_pencere=hedef_pencere, imgsz=imgsz, epok=epok, bolgeler=bolgeler)
    t["kaynaklar"] = [t["kaynaklar"][0], {"ad": "USDA NAIP hava fotoğrafları (Microsoft Planetary Computer `naip`)",
                                          "url": "https://planetarycomputer.microsoft.com/dataset/naip", "lisans": "kamu malı (ABD federal hükümeti)"}]
    t.update(yontem=yontem_metni, readme=set_readme, goruntu_metni="USDA NAIP hava fotoğrafı (~0,6 m, RGB)",
             goruntu_atfi="USDA NAIP hava fotoğrafı (kamu malı).", goruntu_atfi_en="USDA NAIP imagery (public domain).")
    return t
