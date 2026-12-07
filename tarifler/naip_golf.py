"""Tarif: Golf Sahası Öğeleri Segmentasyonu (3 sınıf) - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 07.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "green", "kurallar": [{"golf": "green"}], "en_az_alan_m2": 100, "en_cok_alan_m2": 5000},
    {"ad": "kum_havuzu", "kurallar": [{"golf": "bunker"}], "en_az_alan_m2": 15, "en_cok_alan_m2": 3000},
    {"ad": "fairway", "kurallar": [{"golf": "fairway"}], "en_az_alan_m2": 1000, "en_cok_alan_m2": 150000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_golf", ad="Golf Sahası Öğeleri Segmentasyonu (3 sınıf) - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Georgia, Kuzey Karolina ve Ohio eyaletlerinde 0,6 m NAIP hava fotoğraflarında golf sahalarının green (golf=green), kum havuzu (golf=bunker) ve fairway (golf=fairway) çokgen maskeleri. Sulama ve çim bakımı planlaması, kentsel yeşil alan ve su tüketimi analizleri için.",
    siniflar=SINIFLAR, model_adi="abd-golf-sahasi-seg-naip-yolo11s-seg",
    sinirlar=["Fairway ile rough (uzun çim) arasındaki sınır görüntüde belirsizdir; OSM çizimi elle yapılmıştır.",
              "Çizilmemiş sahalar ve öğeler görüntüde arka plan sayılır.",
              "Tee alanları ayrı sınıf olarak alınmadı (fairway'e çok benziyor)."],
    bolgeler=["north-america/us/georgia", "north-america/us/north-carolina", "north-america/us/ohio"], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
