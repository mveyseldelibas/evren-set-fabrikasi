"""Tarif: Ahır ve Çiftlik Binası Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 02.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "ahir", "kurallar": [{'building': 'barn'}], "en_az_alan_m2": 50, "en_cok_alan_m2": 5000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_ahir", ad="Ahır ve Çiftlik Binası Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Minnesota, Wisconsin, New York eyaletlerinde 0,6 m NAIP hava fotoğraflarında ahır ve çiftlik binalarının (building=barn) çokgen maskeleri. Kırsal yapı envanteri için.",
    siniflar=SINIFLAR, model_adi="abd-ahir-seg-naip-yolo11s-seg",
    sinirlar=['Ahır ile depo ve garaj çatıları çoğu zaman ayırt edilemez.'],
    bolgeler=['north-america/us/minnesota', 'north-america/us/wisconsin', 'north-america/us/new-york'], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
