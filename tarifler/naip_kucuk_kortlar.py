"""Tarif: Pickleball ve Plaj Voleybolu Sahası Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 02.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "pickleball", "kurallar": [{'leisure': 'pitch', 'sport': 'pickleball'}], "en_az_alan_m2": 60, "en_cok_alan_m2": 1500},
    {"ad": "plaj_voleybolu", "kurallar": [{'leisure': 'pitch', 'sport': 'beachvolleyball'}], "en_az_alan_m2": 80, "en_cok_alan_m2": 1500},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_kucuk_kortlar", ad="Pickleball ve Plaj Voleybolu Sahası Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Florida, Arizona, Georgia eyaletlerinde 0,6 m NAIP hava fotoğraflarında pickleball (sport=pickleball) ve plaj voleybolu (sport=beachvolleyball) sahalarının çokgen maskeleri. Spor donatısı envanteri için; iki saha türü ayrı sınıftır.",
    siniflar=SINIFLAR, model_adi="abd-kucuk-kortlar-seg-naip-yolo11s-seg",
    sinirlar=['Pickleball kortları tenis kortlarının içine çizilmiş olabilir.'],
    bolgeler=['north-america/us/florida', 'north-america/us/arizona', 'north-america/us/georgia'], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
