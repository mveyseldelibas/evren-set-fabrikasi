"""Tarif: Akdeniz Sera Alanı Segmentasyonu (Türkiye, Yunanistan, Kıbrıs, İtalya, İspanya) - Sentinel-2 çok zamanlı (OSM)."""
from functools import partial

from tarifler import s2_osm

SINIFLAR = [
    {"ad": "sera", "kurallar": [{"landuse": "greenhouse_horticulture"}], "en_az_alan_m2": 2000, "en_cok_alan_m2": 5000000},
]

TARIF = s2_osm.tarif_olustur(
    id="akdeniz_sera", ad="Akdeniz Sera Alanı Segmentasyonu (Türkiye ve Akdeniz komşuları) - Sentinel-2 çok zamanlı (OSM)",
    aciklama="Akdeniz havzasında (Türkiye, Yunanistan, Kıbrıs, İtalya, İspanya) Sentinel-2 L2A (10 m) görüntülerinde örtü altı tarım (sera) alanlarının (landuse=greenhouse_horticulture) çokgen maskeleri; farklı mevsimlerden en çok 3 gerçek tarih. Türkiye'deki OSM örnekleri yetmediği için komşu Akdeniz ülkeleri eklendi; model Antalya ve Mersin seraları için de kullanılabilir.",
    siniflar=SINIFLAR, model_adi="akdeniz-sera-seg-sentinel2-yolo11s-seg",
    sinirlar=["Tek tek sera binaları değil sera kümeleri etiketlidir; aradaki yollar maskeye girebilir.", "Örneklerin önemli bir kısmı İspanya'nın Almería bölgesindendir."],
    hedef_pencere=800, bolgeler=["europe/turkey", "europe/greece", "europe/cyprus", "europe/italy", "europe/spain"],
)
hazirla = partial(s2_osm.hazirla)
