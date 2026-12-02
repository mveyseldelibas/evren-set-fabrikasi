"""Tarif: Kum ve Çıplak Kaya Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 02.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "kum", "kurallar": [{'natural': 'sand'}], "en_az_alan_m2": 500, "en_cok_alan_m2": 60000},
    {"ad": "ciplak_kaya", "kurallar": [{'natural': 'bare_rock'}], "en_az_alan_m2": 500, "en_cok_alan_m2": 60000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_kum_ve_kaya", ad="Kum ve Çıplak Kaya Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Arizona, Utah, Colorado eyaletlerinde 0,6 m NAIP hava fotoğraflarında kum (natural=sand) ve çıplak kaya (natural=bare_rock) yüzeylerinin çokgen maskeleri. Arazi örtüsü haritalaması için.",
    siniflar=SINIFLAR, model_adi="abd-kum-kaya-seg-naip-yolo11s-seg",
    sinirlar=['Çorak toprak ile kum ve kaya arasındaki sınır belirsizdir.'],
    bolgeler=['north-america/us/arizona', 'north-america/us/utah', 'north-america/us/colorado'], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
