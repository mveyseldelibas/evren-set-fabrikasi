"""Tarif: Atık Su Arıtma Tesisi Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 07.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "atiksu_aritma", "kurallar": [{"man_made": "wastewater_plant"}], "en_az_alan_m2": 400, "en_cok_alan_m2": 140000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_atiksu_aritma", ad="Atık Su Arıtma Tesisi Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Kuzey Karolina, Georgia, Florida, Minnesota ve Arizona eyaletlerinde 0,6 m NAIP hava fotoğraflarında atık su arıtma tesislerinin (man_made=wastewater_plant) çokgen maskeleri. Altyapı envanteri, çevresel izleme ve koku/taşkın risk analizleri için.",
    siniflar=SINIFLAR, model_adi="abd-atiksu-aritma-seg-naip-yolo11s-seg",
    sinirlar=["Tesis çokgeni havuzların yanında idari binaları ve boş alanları da kapsar.",
              "Küçük paket arıtma tesisleri sanayi yapılarına benzer."],
    bolgeler=["north-america/us/north-carolina", "north-america/us/georgia", "north-america/us/florida",
              "north-america/us/minnesota", "north-america/us/arizona"], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
