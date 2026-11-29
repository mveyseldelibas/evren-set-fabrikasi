"""Tarif: Türkiye Arazi Örtüsü Sınıflandırma (EuroSAT tarzı) - Sentinel-2 2021 + ESA WorldCover 2021."""
from functools import partial

from tarifler import s2_yama

SINIFLAR = [
    {"ad": "agac", "tanim": "Ağaç örtüsü (WorldCover 10)"},
    {"ad": "calilik", "tanim": "Çalılık (20)"},
    {"ad": "cayir", "tanim": "Çayır / otsu örtü (30)"},
    {"ad": "tarim", "tanim": "Ekili tarım alanı (40)"},
    {"ad": "yapi", "tanim": "Yapılaşmış alan (50)"},
    {"ad": "ciplak", "tanim": "Çıplak / seyrek bitkili alan (60)"},
    {"ad": "su", "tanim": "Kalıcı su yüzeyi (80)"},
    {"ad": "sulak_alan", "tanim": "Otsu sulak alan (90)"},
]

RASTER = {
    "koleksiyon": "esa-worldcover", "varlik": "map", "yil": 2021,
    "deger_sinif": {10: 0, 20: 1, 30: 2, 40: 3, 50: 4, 60: 5, 80: 6, 90: 7},
    "hedefli": True, "tek_sinif_atla": False, "en_az_kapsama": 0.5, "aday_carpani": 1.6,
    "kaynak_adi": "ESA WorldCover 2021 (v200)",
    "kaynak_satiri": "Etiket haritası: ESA WorldCover 2021 v200 (10 m); görüntüler 2021 yılından",
    "dogruluk_notu": "Etiket ESA'nın bir model ile ürettiği haritadır (yaklaşık %75-80 genel doğruluk), el ile çizilmiş değildir. Saf yama koşulu harita hatasını azaltır ama sıfırlamaz.",
}

YAMA = {"saflik": 0.80, "sinif_tavani": 1800, "en_az_sinif": 150}

TARIF = s2_yama.tarif_olustur(
    id="arazi_ortusu_siniflandirma",
    ad="Türkiye Arazi Örtüsü Sınıflandırma (EuroSAT tarzı) - Sentinel-2 2021 + ESA WorldCover",
    aciklama="Türkiye genelinde Sentinel-2 L2A (10 m, 2021) görüntülerinden kesilmiş 64x64 px'lik (640 m) yamalar ve her yama için tek arazi örtüsü "
             "sınıfı (ağaç, çayır, tarım, yapılaşmış alan, su, sulak alan; çalılık ve çıplak alan yeterli saf yama verirse). Etiket ESA WorldCover 2021'den; yalnız tek sınıfın "
             "en az %80'ini kapladığı yamalar alındı. EuroSAT'ın Türkiye'yi kapsamadığı yerde, aynı biçimde bir Türkiye seti.",
    siniflar=SINIFLAR, model_adi="tr-arazi-ortusu-cls-sentinel2-yolo11s-cls",
    sinirlar=["Etiket, ESA'nın bir model ile ürettiği haritadır (yaklaşık %75-80 genel doğruluk); el ile denetlenmedi.",
              "Çayır, çalılık ve çıplak/seyrek bitkili alan birbirine karışmaya yatkındır.",
              "Etiket 2021 durumunu gösterir; görüntüler de yalnız 2021'den alındı."],
    raster=RASTER, yama=YAMA,
    kaynaklar=[{"ad": "ESA WorldCover 2021 v200 (Microsoft Planetary Computer `esa-worldcover`)", "url": "https://esa-worldcover.org/en",
                "lisans": "CC-BY-4.0; atıf: © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium"}],
    lisans="CC-BY-4.0", lisans_gorunen="CC BY 4.0 (ESA WorldCover'dan türetilmiş etiket; görüntü: Copernicus Sentinel)",
    hedef_pencere=700,
)
TARIF["etiket_notu"] = "Etiketler ESA WorldCover 2021 haritasından gelir (yaklaşık %75-80 doğruluk); doğrulama ölçüsü bu hatayı da içerir."
TARIF["etiket_atfi"] = "© ESA WorldCover project 2021 (CC BY 4.0)"
TARIF["etiket_atfi_en"] = "© ESA WorldCover project 2021, CC BY 4.0."
hazirla = partial(s2_yama.hazirla)
