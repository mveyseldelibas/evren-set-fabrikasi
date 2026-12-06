"""Tarif: Çocuk Oyun Alanı Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 07.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "oyun_alani", "kurallar": [{"leisure": "playground"}], "en_az_alan_m2": 40, "en_cok_alan_m2": 8000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_oyun_alani", ad="Çocuk Oyun Alanı Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Florida, Georgia ve Kuzey Karolina eyaletlerinde 0,6 m NAIP hava fotoğraflarında çocuk oyun alanlarının (leisure=playground) çokgen maskeleri. Mahalle ölçeğinde donatı erişimi, park envanteri ve yürüme mesafesi analizleri için.",
    siniflar=SINIFLAR, model_adi="abd-oyun-alani-seg-naip-yolo11s-seg",
    sinirlar=["Gölgelik ya da ağaç altındaki oyun alanları görüntüde görünmez.",
              "OSM çokgeni bazen yalnız oyun ekipmanını, bazen çevresindeki çim alanı da kapsar."],
    bolgeler=["north-america/us/florida", "north-america/us/georgia", "north-america/us/north-carolina"], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
