"""Tarif: Tenis Kortu Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "tenis_kortu", "kurallar": [{"leisure": "pitch", "sport": "tennis"}], "en_az_alan_m2": 150, "en_cok_alan_m2": 20000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_tenis_kortu", ad="Tenis Kortu Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Florida, Georgia ve Arizona eyaletlerinde 0,6 m NAIP hava fotoğraflarında tenis kortlarının (leisure=pitch + sport=tennis) çokgen maskeleri. Spor tesisi envanteri ve kentsel donatı haritalaması için.",
    siniflar=SINIFLAR, model_adi="abd-tenis-kortu-seg-naip-yolo11s-seg",
    sinirlar=["Yan yana kortlar OSM'de bazen tek çokgen, bazen ayrı ayrı çizilir.", "Pickleball ve basketbol sahaları görünüşçe benzer olabilir."],
    bolgeler=["north-america/us/florida", "north-america/us/georgia", "north-america/us/arizona"], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
