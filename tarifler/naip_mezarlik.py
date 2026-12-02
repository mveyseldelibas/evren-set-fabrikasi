"""Tarif: Mezarlık Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 02.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "mezarlik", "kurallar": [{'landuse': 'cemetery'}, {'amenity': 'grave_yard'}], "en_az_alan_m2": 500, "en_cok_alan_m2": 60000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_mezarlik", ad="Mezarlık Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Georgia, Kuzey Karolina, Massachusetts eyaletlerinde 0,6 m NAIP hava fotoğraflarında mezarlıkların (landuse=cemetery, amenity=grave_yard) çokgen maskeleri. Arazi kullanımı ve kentsel planlama için.",
    siniflar=SINIFLAR, model_adi="abd-mezarlik-seg-naip-yolo11s-seg",
    sinirlar=['Ağaçlık mezarlıklar parka benzer.'],
    bolgeler=['north-america/us/georgia', 'north-america/us/north-carolina', 'north-america/us/massachusetts'], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
