"""Tarif: Akdeniz Zeytinlik Segmentasyonu (Türkiye, Yunanistan, Kıbrıs, İtalya, İspanya) - Sentinel-2 çok zamanlı (OSM)."""
from functools import partial

from tarifler import s2_osm

SINIFLAR = [
    {"ad": "zeytinlik", "kurallar": [{"trees": "olive_trees"}, {"crop": "olive"}], "en_az_alan_m2": 10000, "en_cok_alan_m2": 5000000},
]

TARIF = s2_osm.tarif_olustur(
    id="akdeniz_zeytinlik", ad="Akdeniz Zeytinlik Segmentasyonu (Türkiye ve Akdeniz komşuları) - Sentinel-2 çok zamanlı (OSM)",
    aciklama="Akdeniz havzasında (Türkiye, Yunanistan, Kıbrıs, İtalya, İspanya) Sentinel-2 L2A (10 m) görüntülerinde zeytinlik parsellerinin (trees=olive_trees ya da crop=olive) çokgen maskeleri; farklı mevsimlerden en çok 3 gerçek tarih. Türkiye'de OSM'de yeterli zeytinlik çizilmediği için komşu Akdeniz ülkeleri eklendi; model Türkiye'deki zeytinlikler için de kullanılabilir.",
    siniflar=SINIFLAR, model_adi="akdeniz-zeytinlik-seg-sentinel2-yolo11s-seg",
    sinirlar=["Zeytinlik, makilik ve seyrek ormandan 10 m'de zor ayrılır.", "Yalnız zeytin olarak etiketlenmiş parseller vardır; etiketsiz zeytinlikler arka plan görünür.", "Örneklerin çoğu İspanya ve İtalya'dandır; Türkiye payı küçüktür."],
    hedef_pencere=800, bolgeler=["europe/turkey", "europe/greece", "europe/cyprus", "europe/italy", "europe/spain"],
)
hazirla = partial(s2_osm.hazirla)
