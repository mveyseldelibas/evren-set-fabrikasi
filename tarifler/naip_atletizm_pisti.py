"""Tarif: Atletizm Pisti Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 07.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "atletizm_pisti", "kurallar": [{"leisure": "track"}], "en_az_alan_m2": 1000, "en_cok_alan_m2": 30000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_atletizm_pisti", ad="Atletizm Pisti Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Kuzey Karolina, Ohio, Georgia, Pennsylvania ve Virginia eyaletlerinde 0,6 m NAIP hava fotoğraflarında koşu pistlerinin (leisure=track, çokgen olarak çizilenler) maskeleri. Okul ve spor tesisi envanteri, kentsel donatı planlaması için.",
    siniflar=SINIFLAR, model_adi="abd-atletizm-pisti-seg-naip-yolo11s-seg",
    sinirlar=["Bazı çokgenler yalnız pist şeridini, bazıları ortadaki sahayı da kapsar; OSM çizim alışkanlığı karışıktır.",
              "Çizgi olarak çizilen pistler alınmadı.",
              "Hipodrom ve karting pistleri de leisure=track olabilir; alan süzgeci büyüklerini dışlar."],
    bolgeler=["north-america/us/north-carolina", "north-america/us/ohio", "north-america/us/georgia",
              "north-america/us/pennsylvania", "north-america/us/virginia"], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
