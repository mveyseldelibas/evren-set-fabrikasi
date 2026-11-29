"""Tarif: Akdeniz Balık Çiftliği Segmentasyonu (Türkiye, Yunanistan, Kıbrıs, İtalya, İspanya) - Sentinel-2 çok zamanlı (OSM)."""
from functools import partial

from tarifler import s2_osm

SINIFLAR = [
    {"ad": "balik_ciftligi", "kurallar": [{"landuse": "aquaculture"}, {"man_made": "fish_farm"}, {"aquaculture": "*"}], "en_az_alan_m2": 1500, "en_cok_alan_m2": 2000000},
]

TARIF = s2_osm.tarif_olustur(
    id="akdeniz_balik_ciftligi", ad="Akdeniz Balık Çiftliği Segmentasyonu (Türkiye ve Akdeniz komşuları) - Sentinel-2 çok zamanlı (OSM)",
    aciklama="Akdeniz havzasında (Türkiye, Yunanistan, Kıbrıs, İtalya, İspanya) Sentinel-2 L2A (10 m) görüntülerinde balık çiftliklerinin (landuse=aquaculture, man_made=fish_farm) çokgen maskeleri; farklı mevsimlerden en çok 3 gerçek tarih. Türkiye'de OSM örneği az olduğu için komşu Akdeniz ülkeleri eklendi.",
    siniflar=SINIFLAR, model_adi="akdeniz-balik-ciftligi-seg-sentinel2-yolo11s-seg",
    sinirlar=["Deniz kafesleri küçüktür (birkaç piksel); su üstündeki parlak yansımalar kafesle karışabilir.", "Kara üstündeki havuzlu tesisler ve deniz kafesleri aynı sınıftadır."],
    hedef_pencere=700, bolgeler=["europe/turkey", "europe/greece", "europe/cyprus", "europe/italy", "europe/spain"],
)
hazirla = partial(s2_osm.hazirla)
