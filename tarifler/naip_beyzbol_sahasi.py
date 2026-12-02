"""Tarif: Beyzbol ve Softbol Sahası Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 02.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "beyzbol_sahasi", "kurallar": [{'leisure': 'pitch', 'sport': 'baseball'}, {'leisure': 'pitch', 'sport': 'softball'}], "en_az_alan_m2": 400, "en_cok_alan_m2": 25000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_beyzbol_sahasi", ad="Beyzbol ve Softbol Sahası Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Florida, Georgia, Kuzey Karolina eyaletlerinde 0,6 m NAIP hava fotoğraflarında beyzbol ve softbol sahalarının (leisure=pitch + sport=baseball/softball) çokgen maskeleri. Spor tesisi envanteri ve park planlaması için.",
    siniflar=SINIFLAR, model_adi="abd-beyzbol-sahasi-seg-naip-yolo11s-seg",
    sinirlar=["OSM'de bazı sahalar yalnız iç saha (elmas), bazıları dış saha dahil çizilmiştir; maske boyu tutarsız olabilir."],
    bolgeler=['north-america/us/florida', 'north-america/us/georgia', 'north-america/us/north-carolina'], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
