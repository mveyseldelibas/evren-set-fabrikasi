"""Tarif: Su Kulesi Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 02.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "su_kulesi", "kurallar": [{'man_made': 'water_tower'}], "en_az_alan_m2": 20, "en_cok_alan_m2": 1500},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_su_kulesi", ad="Su Kulesi Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Florida, Georgia, Minnesota eyaletlerinde 0,6 m NAIP hava fotoğraflarında su kulelerinin (man_made=water_tower) çokgen maskeleri. Su altyapısı envanteri için.",
    siniflar=SINIFLAR, model_adi="abd-su-kulesi-seg-naip-yolo11s-seg",
    sinirlar=['Hava fotoğrafında kule tepeden görülür; gölge kulenin yanında uzun bir şekil oluşturur.'],
    bolgeler=['north-america/us/florida', 'north-america/us/georgia', 'north-america/us/minnesota'], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
