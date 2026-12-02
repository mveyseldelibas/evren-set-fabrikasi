"""Tarif: Binicilik Alanı Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 02.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "binicilik", "kurallar": [{'leisure': 'pitch', 'sport': 'equestrian'}, {'leisure': 'horse_riding'}], "en_az_alan_m2": 300, "en_cok_alan_m2": 30000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_binicilik_alani", ad="Binicilik Alanı Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Florida, Kuzey Karolina, Kentucky eyaletlerinde 0,6 m NAIP hava fotoğraflarında binicilik alanlarının (sport=equestrian, leisure=horse_riding) çokgen maskeleri. Kırsal spor ve hayvancılık tesisi envanteri için.",
    siniflar=SINIFLAR, model_adi="abd-binicilik-seg-naip-yolo11s-seg",
    sinirlar=['Çit içindeki kum alan çoğu zaman tarla yoluna benzer.'],
    bolgeler=['north-america/us/florida', 'north-america/us/north-carolina', 'north-america/us/kentucky'], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
