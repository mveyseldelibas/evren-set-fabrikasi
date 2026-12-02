"""Tarif: Silo Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 02.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "silo", "kurallar": [{'man_made': 'silo'}], "en_az_alan_m2": 5, "en_cok_alan_m2": 2000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_silo", ad="Silo Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Minnesota, Iowa, Wisconsin eyaletlerinde 0,6 m NAIP hava fotoğraflarında siloların (man_made=silo) çokgen maskeleri. Tarım ve hayvancılık tesisi envanteri için.",
    siniflar=SINIFLAR, model_adi="abd-silo-seg-naip-yolo11s-seg",
    sinirlar=['Küçük silolar 0,6 m çözünürlükte birkaç piksel kaplar.', 'Silo ile küçük depolama tankı karışabilir.'],
    bolgeler=['north-america/us/minnesota', 'north-america/us/iowa', 'north-america/us/wisconsin'], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
