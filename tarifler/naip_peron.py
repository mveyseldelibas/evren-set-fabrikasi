"""Tarif: Tren Peronu Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 02.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "peron", "kurallar": [{'railway': 'platform'}], "en_az_alan_m2": 50, "en_cok_alan_m2": 5000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_peron", ad="Tren Peronu Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Massachusetts, New York, Illinois eyaletlerinde 0,6 m NAIP hava fotoğraflarında tren ve metro peronlarının (railway=platform) çokgen maskeleri. Raylı sistem altyapısı envanteri için.",
    siniflar=SINIFLAR, model_adi="abd-peron-seg-naip-yolo11s-seg",
    sinirlar=['Kapalı ve yer altı peronları görünmez; çizgi olarak çizilen peronlar alınmadı.'],
    bolgeler=['north-america/us/massachusetts', 'north-america/us/new-york', 'north-america/us/illinois'], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
