"""Tarif: Havaalanı Apronu ve Helikopter Pisti Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 02.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "apron", "kurallar": [{'aeroway': 'apron'}], "en_az_alan_m2": 2000, "en_cok_alan_m2": 100000},
    {"ad": "helipad", "kurallar": [{'aeroway': 'helipad'}], "en_az_alan_m2": 20, "en_cok_alan_m2": 2000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_havaalani_apron", ad="Havaalanı Apronu ve Helikopter Pisti Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Florida, Georgia, Arizona eyaletlerinde 0,6 m NAIP hava fotoğraflarında sivil havaalanı apronlarının (aeroway=apron) ve helikopter pistlerinin (aeroway=helipad) çokgen maskeleri. Havacılık altyapısı envanteri için. Askerî alanlar dışlandı.",
    siniflar=SINIFLAR, model_adi="abd-apron-helipad-seg-naip-yolo11s-seg",
    sinirlar=['Hastane çatısındaki helikopter pistleri çatıyla karışabilir.', 'Büyük apronlar pencere sınırında kesilir.'],
    bolgeler=['north-america/us/florida', 'north-america/us/georgia', 'north-america/us/arizona'], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
