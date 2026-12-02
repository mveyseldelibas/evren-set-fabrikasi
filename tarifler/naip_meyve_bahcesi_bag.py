"""Tarif: Meyve Bahçesi ve Bağ Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 02.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "meyve_bahcesi", "kurallar": [{'landuse': 'orchard'}], "en_az_alan_m2": 2000, "en_cok_alan_m2": 100000},
    {"ad": "bag", "kurallar": [{'landuse': 'vineyard'}], "en_az_alan_m2": 2000, "en_cok_alan_m2": 100000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_meyve_bahcesi_bag", ad="Meyve Bahçesi ve Bağ Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Washington, Oregon, Michigan eyaletlerinde 0,6 m NAIP hava fotoğraflarında meyve bahçelerinin (landuse=orchard) ve bağların (landuse=vineyard) çokgen maskeleri. Tarım envanteri için; iki ürün ayrı sınıftır.",
    siniflar=SINIFLAR, model_adi="abd-meyve-bag-seg-naip-yolo11s-seg",
    sinirlar=["Genç fidanlıklar ve sökülmüş bahçeler OSM'de güncel olmayabilir.", 'Büyük parseller pencere sınırında kesilir.'],
    bolgeler=['north-america/us/washington', 'north-america/us/oregon', 'north-america/us/michigan'], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
