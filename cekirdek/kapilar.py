"""Yayım kapıları (saf fonksiyonlar, ağ yok).

Bir veri seti ve modeli ancak tüm kapılar geçilirse herkese açılır:
  1. veri seti öğe sayısı >= EN_AZ_OGE
  2. başarı ölçüsü >= ESIK (segment ve tespitte mAP50, sınıflandırmada top-1 ile sınıf ortalaması duyarlılığın küçüğü)
  3. lisans izin listesinde (CC0, PDDL, kamu malı, CC-BY-4.0, CC-BY-SA-4.0, ODbL; NC/ND asla)
  4. veri seti README'si ve model kartı boş değil
"""
from __future__ import annotations

EN_AZ_OGE = 1000
ESIK = 0.50
BASLANGIC_ESIK = 0.35      # 02.12 sahip: %35-50 arası "başlangıç modeli" olarak dürüst kartla açılır
EN_AZ_METIN = 200          # README ve kart için anlamlı uzunluk (karakter)

IZINLI_LISANSLAR = {
    "cc0", "cc0-1.0", "pddl", "pddl-1.0", "public-domain", "publicdomain", "kamu-mali",
    "cc-by-4.0", "cc-by-sa-4.0", "odbl", "odbl-1.0",
}
YASAKLI_PARCALAR = ("-nc", "-nd", "noncommercial", "noderiv", "nc-", "nd-")


def lisans_norm(s: str | None) -> str:
    return (s or "").strip().lower().replace("_", "-").replace(" ", "-")


def lisans_izinli(s: str | None) -> bool:
    n = lisans_norm(s)
    if not n or any(p in n for p in YASAKLI_PARCALAR):
        return False
    return n in IZINLI_LISANSLAR


def esik(tarif: dict | None) -> float:
    """19.12: insan sağlığı/güvenliği temalarında (yılan, akrep, kene, zehirli bitki...) yanlış tanıma zarar doğurur;
    otomatik yayım eşiği tarifin `yayim_esigi` değeridir (bu temalarda %70)."""
    return float((tarif or {}).get("yayim_esigi", ESIK))


def baslangic_izinli(tarif: dict | None) -> bool:
    """Sağlık/güvenlik temalarında %35-50 "başlangıç modeli" yayımı yapılmaz."""
    return not (tarif or {}).get("saglik_uyarisi")


def metrik_degeri(gorev: str, m: dict | None) -> float | None:
    """Kapı ölçüsü. segment: maske mAP50 (yoksa kutu mAP50); tespit: mAP50; sınıflandırma: top1."""
    if not m:
        return None
    if gorev == "classify":
        # 02.12: dengesiz sınıflarda top-1 çoğunluk sınıfından şişer (ürün türü: val %76 kışlık tahıl, top-1 %78,5,
        # sınıf ortalaması duyarlılık %48,9). Kapı ölçüsü top-1 ile sınıf ortalaması duyarlılığın küçüğüdür.
        t, r = m.get("top1"), m.get("recall")
        try:
            v = min(float(t), float(r)) if t is not None and r is not None else t
        except (TypeError, ValueError):
            v = t
    elif gorev == "segment":
        v = m.get("mask_mAP50", m.get("mAP50"))
    else:
        v = m.get("mAP50")
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def degerlendir(gorev: str, oge_sayisi: int | None, metrik: dict | None, lisans: str | None,
                readme: str | None, kart: str | None, esik: float = ESIK, en_az_oge: int = EN_AZ_OGE):
    """(gecti, nedenler) döndürür. nedenler: geçilemeyen kapıların Türkçe açıklamaları."""
    nedenler = []
    if oge_sayisi is None or oge_sayisi < en_az_oge:
        nedenler.append(f"öğe sayısı {oge_sayisi} < {en_az_oge}")
    v = metrik_degeri(gorev, metrik)
    if v is None:
        nedenler.append("başarı ölçüsü okunamadı")
    elif v < esik:
        nedenler.append(f"başarı ölçüsü {v:.3f} < {esik:.2f}")
    if not lisans_izinli(lisans):
        nedenler.append(f"lisans izinli değil: {lisans!r}")
    if not readme or len(readme.strip()) < EN_AZ_METIN:
        nedenler.append("veri seti README'si boş ya da çok kısa")
    if not kart or len(kart.strip()) < EN_AZ_METIN:
        nedenler.append("model kartı boş ya da çok kısa")
    return (not nedenler), nedenler


def baslangic_mi(gorev: str, oge_sayisi: int | None, metrik: dict | None, lisans: str | None,
                 readme: str | None, kart: str | None) -> bool:
    """Ölçü %35-50 arasında ve öteki bütün kapılar geçiliyorsa True: model "başlangıç modeli" olarak açılabilir."""
    v = metrik_degeri(gorev, metrik)
    if v is None or not (BASLANGIC_ESIK <= v < ESIK):
        return False
    return degerlendir(gorev, oge_sayisi, metrik, lisans, readme, kart, esik=BASLANGIC_ESIK)[0]
