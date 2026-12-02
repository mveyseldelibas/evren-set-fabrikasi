"""Tarif: Açık Otopark Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 02.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "otopark", "kurallar": [{'amenity': 'parking'}], "en_az_alan_m2": 300, "en_cok_alan_m2": 40000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_otopark", ad="Açık Otopark Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Florida, Georgia, Massachusetts eyaletlerinde 0,6 m NAIP hava fotoğraflarında açık otoparkların (amenity=parking) çokgen maskeleri. Kentsel geçirimsiz yüzey ve park kapasitesi çalışmaları için.",
    siniflar=SINIFLAR, model_adi="abd-otopark-seg-naip-yolo11s-seg",
    sinirlar=['Katlı otoparklar ve bina altı otoparklar da aynı etiketle çizilmiş olabilir.', 'Büyük otoparklar pencere sınırında kesilir.'],
    bolgeler=['north-america/us/florida', 'north-america/us/georgia', 'north-america/us/massachusetts'], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
