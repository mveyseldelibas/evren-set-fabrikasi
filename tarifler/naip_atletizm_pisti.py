"""Tarif: Atletizm Pisti Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 02.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "atletizm_pisti", "kurallar": [{'leisure': 'track'}], "en_az_alan_m2": 2500, "en_cok_alan_m2": 25000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_atletizm_pisti", ad="Atletizm Pisti Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Florida, Georgia, Kuzey Karolina eyaletlerinde 0,6 m NAIP hava fotoğraflarında koşu pistlerinin (leisure=track) çokgen maskeleri. Okul ve stadyum spor donatısı envanteri için.",
    siniflar=SINIFLAR, model_adi="abd-atletizm-pisti-seg-naip-yolo11s-seg",
    sinirlar=['leisure=track bazen at ya da araç yarış pistleri için de kullanılır; çok büyük olanlar alan sınırıyla elendi.'],
    bolgeler=['north-america/us/florida', 'north-america/us/georgia', 'north-america/us/north-carolina'], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
