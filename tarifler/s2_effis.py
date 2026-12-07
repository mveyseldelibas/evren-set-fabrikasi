"""Sentinel-2 L2A + EFFIS yanık alanı çokgenleri: yangın sonrası yanık izi segmentasyonu (07.12.2026).

EFFIS (Avrupa Orman Yangını Bilgi Sistemi) MODIS tabanlı yanık alanı çokgenlerinin Türkiye alt kümesi
(tarifler/ek/effis_tr.geojson.gz, 2019-04 sonrası, 30-60.000 ha; yangin-izi/betikler/effis_tr.py ile üretildi).
s2_osm motorundan farklar:
  - Etiket kaynağı OSM değil EFFIS; her çokgenin yangın başlangıç (FIREDATE) ve son güncelleme (LASTUPDATE) tarihi var.
  - Sahne tarihi yangına göre seçilir: yangın bittikten 2 gün sonra ile başlangıçtan 90 gün sonra arası, en erken
    temiz geçişler (en çok 2, aralarında >= 10 gün). Mevsim ölçütü yok.
  - Etiket tarihe göredir: pencerede yalnız görüntü tarihinden önce bitmiş ve son 300 gün içinde başlamış yangınlar
    çizilir; görüntü aralığında süren bir yangın varsa pencere atılır.
  - Görüntü SWIR sahte renktir (R=B12, G=B8A, B=B04): yanık iz koyu kahve/kırmızı görünür.
  - SCL bulut ölçütü yalnız bulut/sirrus (8, 9, 10) <= %3; gölge (3) <= %8 (yanık yüzey bazen gölge sınıfına düşer), kar (11) <= %5.
"""
from __future__ import annotations

import datetime as dt
import gzip
import json
import random
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tarifler import s2_osm
from tarifler.s2_osm import BOLUM_ORAN, KARO, OFSET, OFSET_TARIHI, PX_M, kumele_ve_bol

EFFIS = Path(__file__).resolve().parent / "ek" / "effis_tr.geojson.gz"
SONRA_EN_AZ, SONRA_EN_COK = 2, 90          # gün: yangın bitişinden sonra / başlangıçtan sonra
ETIKET_GERI_GUN = 300
EN_AZ_ARA = 10
BULUT_SINIF, GOLGE_SINIF = (8, 9, 10), 3
EN_COK_BULUT, EN_COK_GOLGE, EN_COK_KAR = 0.03, 0.08, 0.05
OLCEK = {"B12": 4500.0, "B8A": 5500.0, "B04": 3000.0}


def _g(t: str) -> int:
    return dt.date.fromisoformat(t[:10]).toordinal()


def effis_yukle(log=print) -> list[dict]:
    import numpy as np
    import shapely
    from pyproj import Transformer
    from shapely.geometry import shape
    from tarifler.osm_cikar import ALAN_PROJ
    d = json.load(gzip.open(EFFIS, "rt", encoding="utf-8"))
    ileri = Transformer.from_crs(4326, ALAN_PROJ, always_xy=True)
    son = []
    for i, f in enumerate(d["features"]):
        g = shape(f["geometry"])
        if g.is_empty:
            continue
        g = g if g.is_valid else shapely.make_valid(g)
        p = f["properties"]
        bitis = min(_g(p["LASTUPDATE"]), _g(p["FIREDATE"]) + 30)
        son.append({"id": f"e{i}", "geom": g, "sinif": 0, "ad": p.get("COMMUNE"), "il": p.get("PROVINCE"),
                    "fd": _g(p["FIREDATE"]), "bitis": bitis, "ha": p.get("AREA_HA"), "tarim": p.get("AGRIAREAS")})
    m = shapely.transform(np.array([c["geom"] for c in son], dtype=object),
                          lambda a: np.column_stack(ileri.transform(a[:, 0], a[:, 1])))
    for c, a in zip(son, shapely.area(m)):
        c["alan_m2"] = float(a)
    log(f"EFFIS çokgen: {len(son)}")
    return son


class YanginKaynak(s2_osm.Kaynak):
    BANTLAR = ("B04", "B8A", "B12", "SCL")


class YanginUretici(s2_osm.Uretici):
    def __init__(self, tarif, cokgenler, cikti: Path, tohum, log=print):
        super().__init__(tarif, cokgenler, cikti, tohum, log)
        self.kaynak = YanginKaynak()
        self.idx = {c["id"]: c for c in cokgenler}
        self.yerel = threading.local()

    def isle(self, w):
        self.yerel.w = w
        self.yerel.etiket = None
        return super().isle(w)

    def _gecerli(self, s, sinirlar):
        import numpy as np
        scl = self._scl(s, sinirlar)
        bos = float(np.mean(scl == s2_osm.SCL_NODATA))
        bulut = float(np.mean(np.isin(scl, BULUT_SINIF)))
        golge = float(np.mean(scl == GOLGE_SINIF))
        kar = float(np.mean(scl == s2_osm.SCL_KAR))
        if bos > s2_osm.EN_COK_BOS or bulut > EN_COK_BULUT or golge > EN_COK_GOLGE or kar > EN_COK_KAR:
            return None
        return bulut, golge

    def _pencere_yanginlari(self, sinirlar, epsg):
        import shapely
        from pyproj import Transformer
        geri = Transformer.from_crs(epsg, 4326, always_xy=True)
        w0, s0, w1, s1 = geri.transform_bounds(*sinirlar, densify_pts=21)
        return [self.cokgenler[i] for i in self.agac.query(shapely.box(w0, s0, w1, s1), predicate="intersects")]

    def _sec(self, adaylar, sinirlar, rng):
        ana = self.idx[self.yerel.w["cokgen_id"]]
        bas, son = ana["bitis"] + SONRA_EN_AZ, ana["fd"] + SONRA_EN_COK
        aday = sorted((c for c in adaylar if bas <= _g(c["tarih"]) <= son), key=lambda c: (c["tarih"], c["bulut"]))
        secilen, deneme = [], 0
        for c in aday:
            if len(secilen) >= 2 or deneme >= s2_osm.EN_COK_DENEME:
                break
            if any(abs(_g(c["tarih"]) - _g(s["tarih"])) < EN_AZ_ARA for s in secilen):
                continue
            deneme += 1
            try:
                g = self._gecerli(c, sinirlar)
            except Exception:
                self.say["okumaHatasi"] += 1
                continue
            if g is None:
                self.say["bulutKarBos"] += 1
                continue
            secilen.append({**c, "karo_bulut": g[0], "karo_kar": 0.0})
        if not secilen:
            return []
        epsg = secilen[0]["epsg"]
        d0, d1 = min(_g(s["tarih"]) for s in secilen), max(_g(s["tarih"]) for s in secilen)
        yanginlar = self._pencere_yanginlari(sinirlar, epsg)
        if any(c["fd"] <= d1 and c["bitis"] + SONRA_EN_AZ > d0 for c in yanginlar):
            # görüntü aralığında süren (ya da bitişi görüntüden sonra) bir yangın var: tek ve en erken tarihe in
            secilen = secilen[:1]
            d0 = d1 = _g(secilen[0]["tarih"])
            if any(c["fd"] <= d1 and c["bitis"] + SONRA_EN_AZ > d0 for c in yanginlar):
                self.say["suren_yangin"] += 1
                return []
        self.yerel.etiket = {c["id"] for c in yanginlar if c["bitis"] + SONRA_EN_AZ <= d0 and c["fd"] >= d1 - ETIKET_GERI_GUN}
        return secilen

    def _rgb(self, s, sinirlar):
        import numpy as np
        from rasterio.enums import Resampling
        from rasterio.windows import from_bounds

        def oku(bant):
            def f(ds):
                w = from_bounds(*sinirlar, transform=ds.transform)
                return ds.read(1, window=w, out_shape=(KARO, KARO), resampling=Resampling.bilinear)
            return self.kaynak.oku(s["h"][bant], f)
        ham = np.stack([oku(b) for b in ("B12", "B8A", "B04")]).astype(np.float32)
        gecerli = (ham > 0).all(axis=0)
        if s["tarih"] >= OFSET_TARIHI:
            ham = np.clip(ham - OFSET, 0, None)
        olcek = np.array([OLCEK["B12"], OLCEK["B8A"], OLCEK["B04"]], np.float32)[:, None, None]
        x = np.clip(ham / olcek, 0, 1) ** 0.9 * 255
        return np.transpose(x, (1, 2, 0)).astype(np.uint8), float(1 - gecerli.mean())

    def etiket_satirlari(self, epsg, sinirlar):
        izinli = self.yerel.etiket or set()
        eski_g, eski_c, eski_a = self.geom, self.cokgenler, self.agac
        import shapely
        sec = [c for c in eski_c if c["id"] in izinli]
        if not sec:
            return [], Counter()
        try:
            self.cokgenler, self.geom = sec, [c["geom"] for c in sec]
            self.agac = shapely.STRtree(self.geom)
            return super().etiket_satirlari(epsg, sinirlar)
        finally:
            self.cokgenler, self.geom, self.agac = eski_c, eski_g, eski_a


def hazirla(tarif: dict, cikti: Path, pilot: int | None = None, is_parcacigi: int = 8, tohum: int = 1,
            sure_sn: int = 3 * 3600, log=print) -> dict:
    cikti = Path(cikti)
    for b in BOLUM_ORAN:
        (cikti / "images" / b).mkdir(parents=True, exist_ok=True)
        (cikti / "labels" / b).mkdir(parents=True, exist_ok=True)
    cokgenler = effis_yukle(log)
    hedef = tarif.get("hedef_pencere", 1300)
    penceler = s2_osm.pencere_planla(cokgenler, tarif["siniflar"], hedef if not pilot else max(pilot * 4, 40), tohum,
                                     tarif.get("sinif_tavani") or hedef * 2, log)
    penceler = kumele_ve_bol(penceler, tohum)
    if pilot:
        random.Random("pilot").shuffle(penceler)
        penceler = penceler[:pilot * 2]
    log(f"işlenecek pencere: {len(penceler)}")
    u = YanginUretici(tarif, cokgenler, cikti, tohum, log)
    son, t0 = pilot or hedef, time.time()
    try:
        with ThreadPoolExecutor(max_workers=is_parcacigi) as ex:
            for b in range(0, len(penceler), is_parcacigi * 4):
                if u.say["yazilan_pencere"] >= son or time.time() - t0 > sure_sn:
                    break
                list(ex.map(u.isle, penceler[b:b + is_parcacigi * 4]))
                log(f"  {min(b + is_parcacigi * 4, len(penceler))}/{len(penceler)} | {dict(u.say)} | {time.time() - t0:.0f} sn")
    finally:
        u.kaynak.kapat()
    ozet = s2_osm.ozet_yaz(tarif, u, Counter({"yanik_alan": len(cokgenler)}), {"pbf_tarih": "EFFIS 2026-12-07"}, cikti)
    ozet["kaynak_satiri"] = "Etiket: EFFIS yanık alanı veri tabanı, 2026-12-07 indirimi (Türkiye, 2019-04 sonrası, 30 ha üstü)"
    log(f"bitti: {ozet['goruntu_toplam']} görüntü, {ozet['pencere_toplam']} pencere")
    return ozet


def _n(x) -> str:
    return f"{int(x):,}".replace(",", ".")


def yontem_metni(tarif: dict, ozet: dict) -> str:
    return """1. Etiket kaynağı: EFFIS (Avrupa Orman Yangını Bilgi Sistemi) Hızlı Hasar Değerlendirmesi yanık alanı çokgenleri; Türkiye, yangın başlangıcı 2019-04 sonrası, 30-60.000 ha. Çokgenler MODIS 250 m görüntüsünden çizilmiştir.
2. Her yangın için 224x224 piksellik (10 m, ~2,24 km) pencere; büyük yangınlarda en çok 3 pencere, pencere merkezleri en az 1,5 km aralıklı.
3. Görüntü: Microsoft Planetary Computer `sentinel-2-l2a`. Yangın bitişinden 2 gün sonra ile başlangıcından 90 gün sonra arasındaki en erken temiz geçişler (en çok 2, aralarında en az 10 gün). Bulut ve sirrus (SCL 8-10) en çok %3, gölge (SCL 3) en çok %8, kar en çok %5, boş piksel en çok %0,5.
4. Görüntü SWIR sahte renktir: kırmızı=B12 (2,2 µm), yeşil=B8A (865 nm), mavi=B04. 20 m bantlar 10 m ızgaraya çift doğrusal örneklendi; 2022-01-25 sonrası BOA ofseti (-1000) düşüldü.
5. Etiket tarihe göredir: pencerede görüntü tarihinden önce bitmiş ve son 300 gün içinde başlamış bütün EFFIS yangınları çizildi. Görüntü aralığında süren bir yangın varsa yalnız en erken tarih kaldı ya da pencere atıldı.
6. Bölme: 4 km içindeki pencereler tek kümede; bir kümenin bütün pencereleri aynı bölümde (konum sızıntısı yok), yaklaşık 70/20/10, sabit tohum."""


def set_readme(tarif: dict, ozet: dict, yontem: str) -> str:
    g = ozet["goruntu_bolum"]
    e = ozet["etiket_satiri_bolum_sinif"]
    sinirlar = "".join(f"- {x}\n" for x in tarif["sinirlar"])
    return f"""# {tarif['ad']}

{tarif['aciklama']}

## İçerik

- **{_n(ozet['goruntu_toplam'])} Sentinel-2 görüntüsü**, {_n(ozet['pencere_toplam'])} ayrı konum (224x224 px, 10 m, ~2,24 km), yangından sonraki 1-2 geçiş. Görüntü biçimi: SWIR sahte renk JPEG (R=B12, G=B8A, B=B04).
- Bölümler: eğitim {_n(g.get('train', 0))}, doğrulama {_n(g.get('val', 0))}, test {_n(g.get('test', 0))}. Görüntü yılları: {ozet['yil_dagilimi']}.
- Etiket türü: çokgen (YOLO segmentasyon), tek sınıf `yanik_alan`. Etiket çokgen satırı: eğitim {_n(e.get('train', {}).get('yanik_alan', 0))}, doğrulama {_n(e.get('val', {}).get('yanik_alan', 0))}, test {_n(e.get('test', {}).get('yanik_alan', 0))}.
- {ozet.get('kaynak_satiri', '')}.

## Yöntem

{yontem}

## Sınırlar

{sinirlar}
## Veri kaynakları, lisans ve atıf

- Veri seti lisansı: **CC BY 4.0**.
- Etiket: EFFIS/WILDFIRE Database, © European Union 1995-2026 (https://forest-fire.emergency.copernicus.eu/, yeniden kullanım kaynak belirtilerek serbest, CC BY 4.0). Çokgenler Türkiye için süzüldü, sadeleştirildi (~20 m) ve görüntü penceresine kırpıldı.
- Görüntü: Contains modified Copernicus Sentinel data (Microsoft Planetary Computer `sentinel-2-l2a`).
- Üretim kodu (MIT): set fabrikası deposu, `tarifler/s2_effis.py`, tarif kodu `{tarif['id']}`.
"""


def tarif_olustur(id, ad, aciklama, model_adi, sinirlar, hedef_pencere=1300, imgsz=320, epok=60) -> dict:
    siniflar = [{"ad": "yanik_alan", "tanim": "EFFIS yanık alanı çokgeni (görüntüden önce bitmiş, son 300 gün içinde başlamış yangın)"}]
    t = s2_osm.tarif_olustur(id=id, ad=ad, aciklama=aciklama, siniflar=siniflar, model_adi=model_adi, sinirlar=sinirlar,
                             hedef_pencere=hedef_pencere, imgsz=imgsz, epok=epok)
    t.update(
        kaynaklar=[{"ad": "EFFIS/WILDFIRE Database (European Union)", "url": "https://forest-fire.emergency.copernicus.eu/applications/data-and-services", "lisans": "CC-BY-4.0"},
                   {"ad": "Copernicus Sentinel-2 L2A (Microsoft Planetary Computer)", "url": "https://planetarycomputer.microsoft.com/dataset/sentinel-2-l2a", "lisans": "Copernicus açık veri koşulları (CC-BY-4.0 ile uyumlu)"}],
        lisans="CC-BY-4.0", lisans_gorunen="CC BY 4.0 (etiket: EFFIS © European Union; görüntü: Copernicus Sentinel)",
        yontem=yontem_metni, readme=set_readme, kural_basligi="Sınıf tanımı:",
        goruntu_metni="Sentinel-2 L2A SWIR sahte renk (B12/B8A/B04, 10 m, yangın sonrası)",
        etiket_notu="Etiketler EFFIS'in MODIS 250 m çokgenlerinden gelir; kenarlar 10 m görüntüye göre kabadır, küçük yanmamış adacıklar çokgenin içinde kalır. Doğrulama ölçüsü bu yüzden kötümser olabilir.",
        etiket_atfi="EFFIS/WILDFIRE Database, © European Union 1995-2026 (CC BY 4.0)",
        etiket_atfi_en="Burnt area labels: EFFIS/WILDFIRE Database, (c) European Union 1995-2026 (CC BY 4.0).",
        bolge_metni="Türkiye")
    return t
