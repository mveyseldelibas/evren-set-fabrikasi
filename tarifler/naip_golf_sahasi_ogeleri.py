"""Tarif: Golf Sahası Öğeleri Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 02.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "green", "kurallar": [{'golf': 'green'}], "en_az_alan_m2": 100, "en_cok_alan_m2": 3000},
    {"ad": "bunker", "kurallar": [{'golf': 'bunker'}], "en_az_alan_m2": 20, "en_cok_alan_m2": 3000},
    {"ad": "fairway", "kurallar": [{'golf': 'fairway'}], "en_az_alan_m2": 2000, "en_cok_alan_m2": 60000},
    {"ad": "tee", "kurallar": [{'golf': 'tee'}], "en_az_alan_m2": 30, "en_cok_alan_m2": 2000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_golf_sahasi_ogeleri", ad="Golf Sahası Öğeleri Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Florida, Arizona, Kuzey Karolina eyaletlerinde 0,6 m NAIP hava fotoğraflarında golf sahalarındaki green, kum havuzu (bunker), fairway ve tee alanlarının çokgen maskeleri. Golf sahası bakım ve sulama planlaması için; dört öğe ayrı sınıftır.",
    siniflar=SINIFLAR, model_adi="abd-golf-ogeleri-seg-naip-yolo11s-seg",
    sinirlar=['Fairway pencereden büyük olabilir; maske pencere sınırında kesilir.', 'Bazı sahalarda yalnız bir kısım öğe çizilmiştir.'],
    bolgeler=['north-america/us/florida', 'north-america/us/arizona', 'north-america/us/north-carolina'], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
