"""Tarif: Futbol ve Amerikan Futbolu Sahası Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 02.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "futbol_sahasi", "kurallar": [{'leisure': 'pitch', 'sport': 'soccer'}], "en_az_alan_m2": 1500, "en_cok_alan_m2": 15000},
    {"ad": "amerikan_futbolu_sahasi", "kurallar": [{'leisure': 'pitch', 'sport': 'american_football'}], "en_az_alan_m2": 2500, "en_cok_alan_m2": 12000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_cim_saha", ad="Futbol ve Amerikan Futbolu Sahası Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Florida, Georgia, Kuzey Karolina eyaletlerinde 0,6 m NAIP hava fotoğraflarında futbol (sport=soccer) ve Amerikan futbolu (sport=american_football) sahalarının çokgen maskeleri. Spor tesisi envanteri ve yeşil alan hesabı için; iki saha türü ayrı sınıftır.",
    siniflar=SINIFLAR, model_adi="abd-cim-saha-seg-naip-yolo11s-seg",
    sinirlar=["Çok amaçlı sahalar OSM'de tek spor etiketiyle çizilmiş olabilir; iki sınıf görünüşçe çok benzer."],
    bolgeler=['north-america/us/florida', 'north-america/us/georgia', 'north-america/us/north-carolina'], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
