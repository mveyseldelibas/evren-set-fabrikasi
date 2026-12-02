"""Tarif: Köpek Parkı Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 02.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "kopek_parki", "kurallar": [{'leisure': 'dog_park'}], "en_az_alan_m2": 100, "en_cok_alan_m2": 20000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_kopek_parki", ad="Köpek Parkı Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Florida, Colorado, Washington eyaletlerinde 0,6 m NAIP hava fotoğraflarında köpek parklarının (leisure=dog_park) çokgen maskeleri. Kentsel yeşil alan ve donatı envanteri için.",
    siniflar=SINIFLAR, model_adi="abd-kopek-parki-seg-naip-yolo11s-seg",
    sinirlar=['Çit dışında görünür bir ayırt edici özelliği yoktur; zor bir görevdir.'],
    bolgeler=['north-america/us/florida', 'north-america/us/colorado', 'north-america/us/washington'], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
