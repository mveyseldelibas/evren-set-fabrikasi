"""Tarif: Tribün Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 02.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "tribun", "kurallar": [{'leisure': 'bleachers'}], "en_az_alan_m2": 20, "en_cok_alan_m2": 3000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_tribun", ad="Tribün Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Florida, Georgia, Kuzey Karolina eyaletlerinde 0,6 m NAIP hava fotoğraflarında açık tribünlerin (leisure=bleachers) çokgen maskeleri. Spor tesisi envanteri için.",
    siniflar=SINIFLAR, model_adi="abd-tribun-seg-naip-yolo11s-seg",
    sinirlar=['Küçük tribünler birkaç piksel kaplar.'],
    bolgeler=['north-america/us/florida', 'north-america/us/georgia', 'north-america/us/north-carolina'], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
