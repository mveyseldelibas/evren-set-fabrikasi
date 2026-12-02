"""Tarif: Sera Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 02.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "sera", "kurallar": [{'building': 'greenhouse'}], "en_az_alan_m2": 50, "en_cok_alan_m2": 20000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_sera", ad="Sera Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Florida, Kuzey Karolina, Michigan eyaletlerinde 0,6 m NAIP hava fotoğraflarında seraların (building=greenhouse) çokgen maskeleri. Tarımsal yapı envanteri için.",
    siniflar=SINIFLAR, model_adi="abd-sera-seg-naip-yolo11s-seg",
    sinirlar=['Bahçe tipi küçük seralar birkaç piksel kaplar.'],
    bolgeler=['north-america/us/florida', 'north-america/us/north-carolina', 'north-america/us/michigan'], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
