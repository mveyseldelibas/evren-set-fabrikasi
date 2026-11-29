"""Tarif: Türkiye Tarla Ürünü Sınıflandırma (kışlık tahıl, mısır, diğer) - Sentinel-2 2021 + ESA WorldCereal 2021, yama düzeyi."""
from functools import partial

from tarifler import s2_yama
from tarifler.urun_turu_worldcereal import RASTER as _R, SINIFLAR as _S

SINIFLAR = [dict(s) for s in _S]
RASTER = dict(_R)
RASTER.update({"tek_sinif_atla": False, "en_az_kapsama": 0.3, "aday_carpani": 1.5})
YAMA = {"saflik": 0.80, "sinif_tavani": 2400, "en_az_sinif": 150}

TARIF = s2_yama.tarif_olustur(
    id="urun_turu_siniflandirma",
    ad="Türkiye Tarla Ürünü Sınıflandırma (kışlık tahıl, mısır, diğer) - Sentinel-2 2021 + ESA WorldCereal",
    aciklama="Türkiye'nin tarım alanlarında Sentinel-2 L2A (10 m, 2021) görüntülerinden kesilmiş 64x64 px'lik (640 m) yamalar ve her yama için "
             "ESA WorldCereal 2021'den ürün türü: kışlık tahıl, ana sezon mısır ya da diğer geçici ürün. Yalnız tek ürünün en az %80'ini "
             "kapladığı yamalar alındı. Ürün deseni haritalama ve rekolte izleme için bir başlangıç seti.",
    siniflar=SINIFLAR, model_adi="tr-urun-turu-cls-sentinel2-yolo11s-cls",
    sinirlar=["Kışlık tahıl temmuzda hasat edilir; sonbahar görüntüsünde aynı tarla anız ya da boş görünür, etiket ise yıl boyu aynıdır. "
              "Tarih bilgisi meta.jsonl dosyasındadır; mevsime göre süzmek doğruluğu artırır.",
              "Yazlık tahıl, şeker pancarı, ayçiçeği vb. 'diğer' sınıfında birleşir.",
              "Etiketler ESA WorldCereal model ürünüdür; küçük parselli bölgelerde saf yama azdır, örnekler büyük ovalara (Konya, Çukurova) kayar."],
    raster=RASTER, yama=YAMA,
    kaynaklar=[{"ad": "ESA WorldCereal 10 m 2021 v100 (Zenodo 7875105; Türkiye bölgeleri COG'a çevrildi)",
                "url": "https://zenodo.org/records/7875105",
                "lisans": "CC-BY-4.0; atıf: ESA WorldCereal consortium, Van Tricht vd. 2023, ESSD 15, 5491-5515"}],
    lisans="CC-BY-4.0", lisans_gorunen="CC BY 4.0 (ESA WorldCereal'den türetilmiş etiket; görüntü: Copernicus Sentinel)",
    hedef_pencere=1600,
)
TARIF["etiket_notu"] = "Etiketler ESA WorldCereal 2021 haritalarından gelir (model ürünü); doğrulama ölçüsü bu hatayı da içerir."
TARIF["etiket_atfi"] = "ESA WorldCereal 2021 (CC BY 4.0), Van Tricht vd. 2023"
TARIF["etiket_atfi_en"] = "ESA WorldCereal 2021, CC BY 4.0 (Van Tricht et al. 2023)."
hazirla = partial(s2_yama.hazirla)
