"""Tarif: Gölet Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 02.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "golet", "kurallar": [{'water': 'pond'}], "en_az_alan_m2": 100, "en_cok_alan_m2": 40000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_golet", ad="Gölet Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Florida, Georgia, Kuzey Karolina eyaletlerinde 0,6 m NAIP hava fotoğraflarında göletlerin (water=pond) çokgen maskeleri. Yağmur suyu yönetimi ve sulak alan envanteri için.",
    siniflar=SINIFLAR, model_adi="abd-golet-seg-naip-yolo11s-seg",
    sinirlar=['Kuru mevsimde boş ya da yosunlu göletler suya benzemez.', 'Yağmur suyu tutma havuzları da aynı etiketle çizilir.'],
    bolgeler=['north-america/us/florida', 'north-america/us/georgia', 'north-america/us/north-carolina'], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
