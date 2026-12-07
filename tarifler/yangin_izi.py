"""Tarif: Türkiye Orman ve Arazi Yangını İzi Segmentasyonu - Sentinel-2 SWIR (EFFIS). 07.12.2026."""
from functools import partial

from tarifler import s2_effis

TARIF = s2_effis.tarif_olustur(
    id="yangin_izi", ad="Türkiye Yangın İzi Segmentasyonu - Sentinel-2 SWIR sahte renk (EFFIS etiketli)",
    aciklama="Türkiye'de 2019-2026 arasında 30 hektardan büyük orman, makilik ve arazi yangınlarının yangın sonrası Sentinel-2 görüntülerinde yanık alanı maskeleri. Etiketler Avrupa Orman Yangını Bilgi Sistemi'nden (EFFIS). Yangın sonrası hasar alanının hızlı haritalanması, ağaçlandırma ve erozyon önlemi planlaması, yangın istatistiklerinin uydu ile denetimi için.",
    model_adi="tr-yangin-izi-seg-sentinel2-yolo11s-seg",
    sinirlar=["EFFIS yangın türünü ayırmaz: orman yangını, makilik yangını ve anız yakma gibi tarımsal yakmalar aynı sınıftadır.",
              "Çokgenler MODIS 250 m görüntüsünden çizilmiştir; 10 m görüntüde kenarlar kabadır ve yanmamış küçük adacıklar maskenin içinde kalır.",
              "30 hektardan küçük yangınlar EFFIS'te çoğunlukla yoktur; görüntüdeki küçük yanık izleri arka plan sayılmış olabilir.",
              "Görüntüler yangından sonraki ilk 90 gündendir; eski, bitkiyle kapanmış izler için güvenilir değildir."],
)
hazirla = partial(s2_effis.hazirla)
