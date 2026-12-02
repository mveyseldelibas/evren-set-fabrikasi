"""Tarif: Çiftlik Avlusu Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 02.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "ciftlik_avlusu", "kurallar": [{'landuse': 'farmyard'}], "en_az_alan_m2": 1000, "en_cok_alan_m2": 60000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_ciftlik_avlusu", ad="Çiftlik Avlusu Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Minnesota, Wisconsin, New York eyaletlerinde 0,6 m NAIP hava fotoğraflarında çiftlik avlularının (landuse=farmyard) çokgen maskeleri. Kırsal yerleşim ve tarım işletmesi envanteri için.",
    siniflar=SINIFLAR, model_adi="abd-ciftlik-avlusu-seg-naip-yolo11s-seg",
    sinirlar=["Avlu sınırı OSM'de kişiden kişiye değişir; maske sınırı belirsizdir."],
    bolgeler=['north-america/us/minnesota', 'north-america/us/wisconsin', 'north-america/us/new-york'], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
