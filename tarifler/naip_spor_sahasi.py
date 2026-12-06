"""Tarif: Açık Spor Sahası Segmentasyonu (4 sınıf) - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 07.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "beyzbol", "kurallar": [{"leisure": "pitch", "sport": "baseball"}, {"leisure": "pitch", "sport": "softball"}],
     "en_az_alan_m2": 300, "en_cok_alan_m2": 30000},
    {"ad": "futbol", "kurallar": [{"leisure": "pitch", "sport": "soccer"}], "en_az_alan_m2": 600, "en_cok_alan_m2": 20000},
    {"ad": "amerikan_futbolu", "kurallar": [{"leisure": "pitch", "sport": "american_football"}],
     "en_az_alan_m2": 1500, "en_cok_alan_m2": 15000},
    {"ad": "basketbol", "kurallar": [{"leisure": "pitch", "sport": "basketball"}], "en_az_alan_m2": 150, "en_cok_alan_m2": 3000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_spor_sahasi", ad="Açık Spor Sahası Segmentasyonu (4 sınıf) - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Florida, Georgia ve Kuzey Karolina eyaletlerinde 0,6 m NAIP hava fotoğraflarında açık spor sahalarının (leisure=pitch; beyzbol/softbol, futbol, Amerikan futbolu, basketbol) çokgen maskeleri. Kentsel donatı ve spor tesisi envanteri, okul ve park alanı planlaması için.",
    siniflar=SINIFLAR, model_adi="abd-spor-sahasi-seg-naip-yolo11s-seg",
    sinirlar=["Atletizm pistinin ortasındaki saha futbol ya da Amerikan futbolu olarak etiketlenmiş olabilir.",
              "Çok amaçlı sahalarda OSM tek bir spor yazar; görüntü başka bir sporu da gösterebilir.",
              "Ağaç gölgesi altındaki basketbol sahaları görüntüde seçilemeyebilir."],
    bolgeler=["north-america/us/florida", "north-america/us/georgia", "north-america/us/north-carolina"], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
