"""Tarif: Basketbol Sahası Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 02.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "basketbol_sahasi", "kurallar": [{'leisure': 'pitch', 'sport': 'basketball'}], "en_az_alan_m2": 100, "en_cok_alan_m2": 2500},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_basketbol_sahasi", ad="Basketbol Sahası Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Florida, Georgia, Kuzey Karolina eyaletlerinde 0,6 m NAIP hava fotoğraflarında basketbol sahalarının (leisure=pitch + sport=basketball) çokgen maskeleri. Okul, park ve konut sitelerindeki spor donatısı envanteri için.",
    siniflar=SINIFLAR, model_adi="abd-basketbol-sahasi-seg-naip-yolo11s-seg",
    sinirlar=["Yarım saha ve okul bahçesindeki çizgili asfalt alanlar OSM'de her zaman işaretli değildir.", 'Tenis ve pickleball kortlarına görünüşçe benzer.'],
    bolgeler=['north-america/us/florida', 'north-america/us/georgia', 'north-america/us/north-carolina'], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
