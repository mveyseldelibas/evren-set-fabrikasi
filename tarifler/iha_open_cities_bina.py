"""Tarif: İHA ortofotosunda bina ayak izi segmentasyonu (Open Cities AI, 7 Afrika şehri). 04.12.2026.

Yerelde kurulur (evren-katkilari/iha-setleri/open_cities.py) ve `kurulum` sürümünden yüklenir.
"""
from tarifler import iha_hazir


def yontem_metni(tarif: dict, ozet: dict) -> str:
    bos = ozet.get("bos_karo")
    bos_satiri = (f"\n6. Binasız karolar: hiç bina içermeyen pencerelerin (çoğu Zanzibar kırsalı) yalnız {bos} tanesi tutuldu, "
                  f"{ozet.get('bos_karo_atilan')} tanesi atıldı. Böylece set kırsal boş alana kaymadı, ama model binasız "
                  f"sahneyi de gördü.") if bos is not None else ""
    return """1. Kaynak: Open Cities AI Challenge `train_tier_1` bölümü (GFDRR). 7 Afrika şehrinde İHA ile çekilmiş 2-20 cm ortofotolar ve elle çizilip denetlenmiş bina çokgenleri. Görüntüler kaynaktan doğrudan okundu; ara kopya yok.
2. Örnekleme: her sahne yaklaşık 15 cm/piksele indirildi (sahne daha kabaysa kendi çözünürlüğünde kaldı). Görüntü 640x640 px pencerelere bölündü; bir pencere yaklaşık 96 m.
3. Pencere seçimi: en az %98'i dolu ve tamamen etiketli alanın içinde kalan pencereler alındı. Etiketli alan, sahnedeki bütün bina çokgenlerinin dışbükey zarfı. Her sahneden en çok 140 pencere, sabit tohumla rastgele.
4. Etiket: pencereye kırpılmış bina çokgenleri. 30 piksel²'den küçük parçalar atıldı. Dış sınır YOLO çokgeni olarak yazıldı; iç avlular korunmaz.
5. Bölme: şehir ve 400 m'lik blok birlikte bir küme sayıldı. Bir kümenin bütün pencereleri aynı bölüme gitti, yaklaşık 70/15/15.""" + bos_satiri


def ek_icerik(ozet: dict) -> str:
    s = ", ".join(f"{k} {v}" for k, v in ozet.get("sehir_dagilimi", {}).items())
    return f"- Şehir dağılımı (görüntü): {s}.\n"


TARIF = {
    "id": "iha_open_cities_bina",
    "ad": "İHA Bina Ayak İzi Segmentasyonu - Open Cities AI (15 cm, 7 Afrika şehri)",
    "aciklama": ("İHA ortofotolarında (yaklaşık 15 cm) bina çatılarının çokgen maskeleri. Kaynak: Open Cities AI. "
                 "Belediye İHA uçuşlarından bina envanteri, kaçak yapı ön taraması ve afet sonrası hızlı haritalama "
                 "için başlangıç modeli."),
    "gorev": "segment",
    "siniflar": [{"ad": "bina", "tanim": "çatısı görünen her bina (Open Cities elle çizim; kulübe, depo ve ek yapı dahil)"}],
    "lisans": "ODbL-1.0",
    "lisans_gorunen": "ODbL 1.0 (Open Cities AI Challenge veri setinden türetilmiş)",
    "kaynaklar": [{"ad": "Open Cities AI Challenge Dataset (GFDRR, Radiant MLHub, doi:10.34911/rdnt.f94cxb)",
                   "url": "https://source.coop/open-cities/ai-challenge", "lisans": "ODbL-1.0"}],
    "atif_metni": ("Global Facility for Disaster Reduction and Recovery (GFDRR), Open Cities AI Challenge Dataset, "
                   "Version 1.0, Radiant MLHub, 2020. doi:10.34911/rdnt.f94cxb"),
    "goruntu_metni": "İHA ortofotosu, yaklaşık 15 cm, RGB",
    "bolge_metni": "Akra, Darüsselam, Kampala, Monrovia, Niamey, Pointe-Noire ve Zanzibar",
    "goruntu_atfi": "Open Cities AI Challenge (GFDRR, ODbL 1.0) İHA ortofotoları.",
    "goruntu_atfi_en": "Imagery and labels: Open Cities AI Challenge Dataset (GFDRR), ODbL 1.0.",
    "etiket_atfi": "Open Cities AI Challenge (GFDRR) bina çokgenleri (ODbL 1.0)",
    "etiket_atfi_en": "",
    "etiket_notu": ("Etiketler elle çizilip denetlendi, ama sahne kenarında ve ağaç altında eksik bina olabilir; "
                    "doğrulama ölçüsü bu yüzden biraz kötümser olabilir."),
    "kume_adi": "Blok (400 m)",
    "mimari": "yolo11s-seg", "imgsz": 640, "epok": 50,
    "model_adi": "iha-bina-seg-opencities-yolo11s-seg",
    "sinirlar": [
        "Görüntüler Afrika şehirlerinden; Türkiye'deki çatı türleri (kiremit, beton teras) daha az temsil ediliyor. Türkiye'de kullanmadan önce yerel örnekle sınayın.",
        "Bitişik nizam binalar tek çokgende birleşebilir.",
        "15 cm dışındaki çözünürlüklerde (özellikle 30 cm üstü uydu görüntüsü) başarı düşer.",
    ],
    "kaynak_kisa": "Open Cities AI İHA ortofotoları",
    "yontem": yontem_metni, "readme": iha_hazir.set_readme, "ek_icerik": ek_icerik,
}
hazirla = iha_hazir.hazirla
