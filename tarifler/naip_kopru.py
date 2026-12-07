"""Tarif: Köprü Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 07.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "kopru", "kurallar": [{"man_made": "bridge"}], "en_az_alan_m2": 100, "en_cok_alan_m2": 100000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_kopru", ad="Köprü Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Ohio, Kuzey Karolina ve Georgia eyaletlerinde 0,6 m NAIP hava fotoğraflarında köprü ve viyadük tabliyelerinin (man_made=bridge çokgenleri) maskeleri. Ulaşım ağı envanteri, taşkın ve deprem sonrası erişilebilirlik analizi için.",
    siniflar=SINIFLAR, model_adi="abd-kopru-seg-naip-yolo11s-seg",
    sinirlar=["Yalnız köprü dış çizgisi (man_made=bridge) çizilmiş köprüler var; yalnız yol çizgisinde bridge=yes olanlar alınmadı.",
              "Kavşak üst geçitlerinde alttaki yol ile tabliye ayrımı görüntüde zor seçilir.",
              "Ağaç gölgesi altındaki küçük dere köprüleri görünmeyebilir."],
    bolgeler=["north-america/us/ohio", "north-america/us/north-carolina", "north-america/us/georgia"], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
