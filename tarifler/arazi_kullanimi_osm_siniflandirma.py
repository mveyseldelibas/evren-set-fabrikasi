"""Tarif: Türkiye Arazi Kullanımı Sınıflandırma (yama) - Sentinel-2 + OpenStreetMap (02.12.2026).

Bu tarif, nesne bölütlemede zayıf kalan OSM alan setlerinin (konut %40, sanayi %39, orman %29, tarla %23, maden %28,
bağ-bahçe %12, çayır %13, çalılık %4 maske mAP50) yerine geçen TEK çok sınıflı settir; aynı sınıflar için ayrı ayrı
yeni set açılmaz. Yama 640 m; çokgen en az 30 ha (saf yama ancak büyük çokgenden çıkar).
"""
from functools import partial

from tarifler import s2_osm_yama

ALAN = {"en_az_alan_m2": 300000, "en_cok_alan_m2": 50000000}
SINIFLAR = [
    {"ad": "konut", "tanim": "Konut alanı (landuse=residential)", "kurallar": [{"landuse": "residential"}], **ALAN},
    {"ad": "ticari", "tanim": "Ticaret alanı (landuse=commercial/retail)", "kurallar": [{"landuse": "commercial"}, {"landuse": "retail"}], **ALAN},
    {"ad": "sanayi", "tanim": "Sanayi alanı (landuse=industrial)", "kurallar": [{"landuse": "industrial"}], **ALAN},
    {"ad": "tarla", "tanim": "Tarla (landuse=farmland)", "kurallar": [{"landuse": "farmland"}], **ALAN},
    {"ad": "bag_bahce", "tanim": "Meyve bahçesi ve bağ (landuse=orchard/vineyard)", "kurallar": [{"landuse": "orchard"}, {"landuse": "vineyard"}], **ALAN},
    {"ad": "orman", "tanim": "Orman (landuse=forest, natural=wood)", "kurallar": [{"landuse": "forest"}, {"natural": "wood"}], **ALAN},
    {"ad": "cayir_mera", "tanim": "Çayır ve mera (landuse=meadow, natural=grassland)", "kurallar": [{"landuse": "meadow"}, {"natural": "grassland"}], **ALAN},
    {"ad": "calilik", "tanim": "Çalılık ve funda (natural=scrub/heath)", "kurallar": [{"natural": "scrub"}, {"natural": "heath"}], **ALAN},
    {"ad": "maden", "tanim": "Maden ve taş ocağı (landuse=quarry)", "kurallar": [{"landuse": "quarry"}], **ALAN},
]

TARIF = s2_osm_yama.tarif_olustur(
    id="arazi_kullanimi_osm_siniflandirma",
    ad="Türkiye Arazi Kullanımı Sınıflandırma (yama) - Sentinel-2 + OpenStreetMap",
    aciklama="Türkiye genelinde Sentinel-2 L2A (10 m) görüntülerinden kesilmiş 64x64 px'lik (640 m) yamalar ve her yama için tek arazi kullanımı "
             "sınıfı: konut, ticaret, sanayi, tarla, bağ-bahçe, orman, çayır-mera, çalılık, maden. Etiket OpenStreetMap çokgenlerinden; yalnız tek "
             "sınıfın en az %80'ini kapladığı yamalar alındı. ESA WorldCover'ın arazi ÖRTÜSÜNE karşılık arazi KULLANIMI sorar (konut, sanayi, maden ayrımı).",
    siniflar=SINIFLAR, model_adi="tr-arazi-kullanimi-osm-cls-sentinel2-yolo11s-cls",
    sinirlar=["OSM arazi kullanımı çokgenleri eksik ve kaba çizilmiş olabilir; doğrulama ölçüsü bu hatayı da içerir.",
              "Konut, ticaret ve sanayi 10 m görüntüde birbirine benzer; bu üç sınıf arasında karışma beklenir.",
              "Az saf yama veren sınıflar (özellikle ticaret) eğitimde 150 yamanın altında kalırsa setten çıkarılır."],
    yama={"saflik": 0.80, "sinif_tavani": 1500, "en_az_sinif": 150},
    hedef_pencere=1400,
)
TARIF["etiket_notu"] = "Etiketler OpenStreetMap çokgenlerinden gelir ve eksiktir; doğrulama ölçüsü bu hatayı da içerir."
hazirla = partial(s2_osm_yama.hazirla)
