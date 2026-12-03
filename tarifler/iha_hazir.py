"""Hazır (dışarıda kurulmuş) İHA setleri için ortak tarif parçaları (04.12.2026).

Bu setler fabrikada kurulmaz: yerelde kurulup `kurulum` GitHub sürümüne konur, gece koşusu oradan indirip yükler.
Kurulum betikleri: evren-katkilari/iha-setleri/ (open_cities.py, floodnet.py).
"""
from __future__ import annotations


def _n(x) -> str:
    return f"{int(x):,}".replace(",", ".")


def hazirla(tarif, calisma):
    raise RuntimeError(f"{tarif['id']} fabrikada kurulmaz; yerel kurulum `kurulum` sürümünden gelmeli")


def set_readme(tarif: dict, ozet: dict, yontem: str) -> str:
    g, p = ozet["goruntu_bolum"], ozet["pencere_bolum"]
    e, gi = ozet["etiket_satiri_bolum_sinif"], ozet["goruntu_sayisi_sinifi_iceren"]
    bolum = "".join(f"| {b} | {_n(p.get(b, 0))} | {_n(g.get(b, 0))} |\n" for b in ("train", "val", "test"))
    sinif = "".join(
        f"| {i} | `{s}` | {_n(sum(gi.get(b, {}).get(s, 0) for b in gi))} | {_n(sum(e.get(b, {}).get(s, 0) for b in e))} |\n"
        for i, s in enumerate(ozet["siniflar"]))
    tanim = "".join(f"- `{s['ad']}`: {s['tanim']}\n" for s in tarif["siniflar"])
    kaynaklar = "".join(f"- {k['ad']}: {k['url']} ({k['lisans']})\n" for k in tarif["kaynaklar"])
    sinirlar = "".join(f"- {x}\n" for x in tarif["sinirlar"])
    ek = tarif.get("ek_icerik", lambda o: "")(ozet)
    return f"""# {tarif['ad']}

{tarif['aciklama']}

## İçerik

- **{_n(ozet['goruntu_toplam'])} görüntü** ({tarif['goruntu_metni']}). Etiket türü: çokgen (YOLO segmentasyon). Görüntü biçimi: RGB JPEG, 640x640 px.
- {ozet.get('kaynak_satiri', '')}.
{ek}
| Bölüm | {tarif.get('kume_adi', 'Küme')} | Görüntü |
|---|--:|--:|
{bolum}
| YOLO sınıfı | Ad | Sınıfı içeren görüntü | Etiket (çokgen satırı) |
|--:|---|--:|--:|
{sinif}
Sınıf tanımları:
{tanim}
## Nasıl hazırlandı

{yontem}

## Sınırlar

{sinirlar}
## Lisans ve atıf

- Veri seti lisansı: **{tarif['lisans_gorunen']}**.
{kaynaklar}- Atıf: {tarif['atif_metni']}
- Bu set kaynak verinin kırpılmış ve yeniden örneklenmiş bir türevidir; özgün veri setiyle aynı lisansla paylaşılır.
"""
