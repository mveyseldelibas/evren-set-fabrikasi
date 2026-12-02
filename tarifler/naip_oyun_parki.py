"""Tarif: Çocuk Oyun Parkı Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 02.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "oyun_parki", "kurallar": [{'leisure': 'playground'}], "en_az_alan_m2": 80, "en_cok_alan_m2": 5000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_oyun_parki", ad="Çocuk Oyun Parkı Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Florida, Georgia, Massachusetts eyaletlerinde 0,6 m NAIP hava fotoğraflarında çocuk oyun parklarının (leisure=playground) çokgen maskeleri. Kentsel donatı ve erişilebilirlik çalışmaları için.",
    siniflar=SINIFLAR, model_adi="abd-oyun-parki-seg-naip-yolo11s-seg",
    sinirlar=['Ağaç altındaki oyun parkları havadan görünmez.', 'OSM çokgeni bazen yalnız oyun aletlerini, bazen tüm parsel alanını kapsar.'],
    bolgeler=['north-america/us/florida', 'north-america/us/georgia', 'north-america/us/massachusetts'], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
