"""Tarif: İskele Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 02.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "iskele", "kurallar": [{'man_made': 'pier'}], "en_az_alan_m2": 20, "en_cok_alan_m2": 20000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_iskele", ad="İskele Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Florida, Minnesota, Massachusetts eyaletlerinde 0,6 m NAIP hava fotoğraflarında iskelelerin (man_made=pier) çokgen maskeleri. Kıyı yapıları envanteri için.",
    siniflar=SINIFLAR, model_adi="abd-iskele-seg-naip-yolo11s-seg",
    sinirlar=["OSM'de çizgi olarak çizilen iskeleler alınmadı; yalnız çokgen olanlar var.", 'Tekne ve gölgeler iskele kenarını bozabilir.'],
    bolgeler=['north-america/us/florida', 'north-america/us/minnesota', 'north-america/us/massachusetts'], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
