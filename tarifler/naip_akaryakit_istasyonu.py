"""Tarif: Akaryakıt İstasyonu Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 02.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "akaryakit_istasyonu", "kurallar": [{'amenity': 'fuel'}], "en_az_alan_m2": 150, "en_cok_alan_m2": 8000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_akaryakit_istasyonu", ad="Akaryakıt İstasyonu Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Florida, Georgia, Kuzey Karolina eyaletlerinde 0,6 m NAIP hava fotoğraflarında akaryakıt istasyonlarının (amenity=fuel) çokgen maskeleri. Ulaşım altyapısı ve risk haritalaması için.",
    siniflar=SINIFLAR, model_adi="abd-akaryakit-istasyonu-seg-naip-yolo11s-seg",
    sinirlar=['OSM çokgeni bazen yalnız kanopiyi, bazen tüm parseli kapsar.'],
    bolgeler=['north-america/us/florida', 'north-america/us/georgia', 'north-america/us/north-carolina'], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
