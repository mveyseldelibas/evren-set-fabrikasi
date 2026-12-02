"""Tarif: Depolama Tankı Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 02.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "depolama_tanki", "kurallar": [{'man_made': 'storage_tank'}], "en_az_alan_m2": 20, "en_cok_alan_m2": 15000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_depolama_tanki", ad="Depolama Tankı Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Florida, Georgia, Kuzey Karolina eyaletlerinde 0,6 m NAIP hava fotoğraflarında depolama tanklarının (man_made=storage_tank) çokgen maskeleri. Sanayi tesisi envanteri ve risk haritalaması için.",
    siniflar=SINIFLAR, model_adi="abd-depolama-tanki-seg-naip-yolo11s-seg",
    sinirlar=['Su, yakıt ve kimyasal tanklar ayırt edilmez.', 'Gölgeler tankın yanında ikinci bir daire gibi görünebilir.'],
    bolgeler=['north-america/us/florida', 'north-america/us/georgia', 'north-america/us/north-carolina'], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
