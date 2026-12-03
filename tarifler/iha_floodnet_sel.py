"""Tarif: İHA sel sonrası sahne segmentasyonu (FloodNet Track 1, Harvey Kasırgası). 04.12.2026.

Yerelde kurulur (evren-katkilari/iha-setleri/floodnet.py) ve `kurulum` sürümünden yüklenir.
"""
from tarifler import iha_hazir


def yontem_metni(tarif: dict, ozet: dict) -> str:
    return """1. Kaynak: FloodNet Track 1, gözetimli bölüm. 2017 Harvey Kasırgası sonrasında Teksas'ta DJI Mavic Pro ile çekilmiş 4000x3000 İHA görüntüleri ve piksel düzeyinde elle çizilmiş 10 sınıflı maskeler (arka plan dahil).
2. Küçültme ve karolama: görüntü 1280x960'a küçültüldü (yaklaşık 4-5 cm/piksel), sonra bindirmesiz 2x2 karoya, yani 640x480 px'e bölündü. Maske en yakın komşu yöntemiyle küçültüldü.
3. Etiket: her sınıfın bağlı bileşenleri YOLO çokgenine çevrildi. Delikli bileşenler, örneğin bir yapı adasını çevreleyen yol, delik kalmayana kadar ikiye bölündü; böylece dış sınır iç boşluğu doldurmaz. 40 piksel²'den küçük parçalar atıldı.
4. Bölme: FloodNet'in kendi train/val/test bölmesi korundu. Bir görüntünün dört karosu hep aynı bölümde."""


TARIF = {
    "id": "iha_floodnet_sel",
    "ad": "İHA Sel Sonrası Hasar Segmentasyonu - FloodNet (9 sınıf)",
    "aciklama": ("Sel sonrası İHA görüntülerinde su basmış ve basmamış bina ile yolun, su, ağaç, araç, havuz ve çimin "
                 "çokgen maskeleri. Kaynak: FloodNet, Harvey Kasırgası. Afet sonrası ilk saatlerde hangi bina ve yolun "
                 "suda kaldığını İHA görüntüsünden çıkarmak için başlangıç modeli."),
    "gorev": "segment",
    "siniflar": [
        {"ad": "bina_su_basmis", "tanim": "çevresi ya da kendisi su altında görünen bina"},
        {"ad": "bina_su_basmamis", "tanim": "su ulaşmamış bina"},
        {"ad": "yol_su_basmis", "tanim": "su altındaki yol kesimi"},
        {"ad": "yol_su_basmamis", "tanim": "kuru yol"},
        {"ad": "su", "tanim": "yol ve bina dışındaki su yüzeyi (sel suyu, gölet, kanal)"},
        {"ad": "agac", "tanim": "ağaç taçları"},
        {"ad": "arac", "tanim": "kara taşıtları"},
        {"ad": "havuz", "tanim": "yüzme havuzu"},
        {"ad": "cim", "tanim": "çim ve otlak"},
    ],
    "lisans": "custom",
    "lisans_gorunen": "CDLA-Permissive-1.0 (FloodNet veri setinden türetilmiş)",
    "kaynaklar": [{"ad": "FloodNet Track 1 (BinaLab, University of Maryland Baltimore County)",
                   "url": "https://github.com/BinaLab/FloodNet-Supervised_v1.0", "lisans": "CDLA-Permissive-1.0"}],
    "atif_metni": ("M. Rahnemoonfar, T. Chowdhury, A. Sarkar, D. Varshney, M. Yari, R. Murphy, \"FloodNet: A High "
                   "Resolution Aerial Imagery Dataset for Post Flood Scene Understanding\", IEEE Access, 2021. "
                   "doi:10.1109/ACCESS.2021.3090981"),
    "goruntu_metni": "İHA görüntüsü, yaklaşık 4-5 cm, RGB, 640x480 karo",
    "bolge_metni": "Teksas (ABD), Harvey Kasırgası sonrası",
    "goruntu_atfi": "FloodNet (BinaLab, CDLA-Permissive-1.0) İHA görüntüleri.",
    "goruntu_atfi_en": "Imagery and labels: FloodNet (BinaLab), CDLA-Permissive-1.0.",
    "etiket_atfi": "FloodNet elle çizilmiş maskeleri (CDLA-Permissive-1.0)",
    "etiket_atfi_en": "",
    "etiket_notu": ("Etiketler piksel maskesinden çokgene çevrildi. Çim, ağaç ve yol gibi geniş alan sınıfları parçalara "
                    "bölündüğü için örnek sayımı gerçek nesne sayısı değildir; bu sınıflarda maske ölçüsüne bakın."),
    "kume_adi": "Özgün görüntü",
    "mimari": "yolo11s-seg", "imgsz": 640, "epok": 50,
    "model_adi": "iha-sel-hasar-seg-floodnet-yolo11s-seg",
    "sinirlar": [
        "Tek bir olaydan (Harvey, 2017) ve ABD banliyö dokusundan. Türkiye'deki sel ve yapı tipinde başarı düşebilir; kullanmadan önce yerel örnekle sınayın.",
        "Su basmış ve basmamış bina ayrımı görece az örnekle öğreniliyor; bu iki sınıfın ölçüsü genel ortalamadan düşük olabilir.",
        "Çim, ağaç ve yol gibi alan sınıfları örnek segmentasyonuna doğal olarak uymaz; çıktıyı alan haritası gibi kullanın.",
    ],
    "kaynak_kisa": "FloodNet İHA görüntüleri",
    "yontem": yontem_metni, "readme": iha_hazir.set_readme,
}
hazirla = iha_hazir.hazirla
