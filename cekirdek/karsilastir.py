"""Mimari karşılaştırması: boş günlük eğitim haklarını aynı sette başka mimarilerle eğitimle doldurur (02.12.2026).

Sahip (02.12): önce "maksimum yap günlük", ardından "puan için değil, faydalı olsun" (yalnız %35-50 zayıf setler).
Sahip (12.12): "belirledik ama yetmedi" -> günlük eğitim haklarını doldur: yayımlanmış setler ve ölçüsü EN_AZ_OLCU
üstündeki zayıf setler de karşılaştırmaya girer. Öncelik: kapıya yakın zayıf (%35-50) > yayımlanmış > öteki zayıf.
Eğitimler herkese açık projede koşar (eğitim bitişi ve model oluşturma olayları yalnız açık projede sayılır).

Kurallar (sayı şişirme yok, her eğitim gerçek bir ölçüm):
  - Aynı set sürümü, farklı mimari. Her set ve mimari için EN ÇOK BİR eğitim; denenen bir daha denenmez.
  - Sonuç setin README'sine "Mimari karşılaştırması" tablosu olarak yazılır (hangi mimari bu veride ne veriyor).
  - Model gizli kalır; yalnız kapıyı (%50) geçen mimari yayıma girer, kartında karşılaştırma tablosu olur.
  - Maliyet: eğitim başına egitim.maliyet_uygun; bakiye EN_AZ_BAKIYE altına düşerse yeni eğitim başlatılmaz.
  - Platform kuru koşuda mimariyi tanımazsa mimari 'gecersiz' işaretlenir ve o sette yeniden denenmez.
"""
from __future__ import annotations

from cekirdek import egitim, kapilar, kartlar
from cekirdek import kuyruk as kq

VARYANT = {
    "segment": ["yolo11m-seg", "yolov8s-seg", "yolo11n-seg", "yolo26s-seg", "yolov8m-seg"],
    "classify": ["yolo11m-cls", "yolov8s-cls", "yolo11n-cls", "yolo26s-cls"],
    "detect": ["yolo11m", "yolov8s", "yolo11n", "yolo26s"],
}
EN_AZ_BAKIYE = 2600.0        # 01.01.2027: sahibin alt sınırı (eskiden 500)
EN_AZ_OLCU = 0.10           # bunun altındaki setlerde (etiket sorunu baskın) mimari değişikliği anlamlı değil
BOLUM = "## Mimari karşılaştırması"
SECICI = True               # 18.12 sahip: "24 model yeterli": yalnız açık tabandan iyi olan ve hafif (n) sürüm açılır
PLATFORM_MODEL_YAYIN = 10   # platformun günlük model yayımı puan tavanı (fabrika dışı yayımlar da sayılır)


def varyant_tarif(tarif: dict, mimari: str) -> dict:
    t = dict(tarif)
    t["mimari"] = mimari
    t["model_adi"] = (tarif["model_adi"].replace(tarif["mimari"], mimari) if tarif["mimari"] in tarif["model_adi"]
                      else f"{tarif['model_adi']}-{mimari}")
    return t


def _denenmis(o: dict) -> set:
    # Platform tarafında düşen eğitim (ör. 11.12 sunucu diski doldu) bir kez yeniden denenebilir.
    s = {o.get("mimari_taban")} | {m for m, k in (o.get("karsilastirma") or {}).items()
                                      if k.get("durum") != "platform_hata" and "son 24 saat" not in str(k.get("neden")).lower()}   # 01.01.2027: sınır dolunca yanlışlıkla geçersiz sayılanlar
    iy = o.get("iyi") or {}
    if iy.get("mimari"):
        s.add(iy["mimari"])
    return s


def adaylar(f) -> list:
    """(öncelik, öğe, tarif, mimari) listesi: kapıya yakın setler ve ucuz/bilgi verici mimariler önce."""
    adlar = {m.get("name") for m in f.api.modeller()}
    c = []
    for o in f.d.kuyruk["ogeler"]:
        if o["durum"] not in ("zayif", "yayimlandi") or not o.get("surum_id") or not o.get("proje_id"):
            continue
        olcu = (o.get("metrik") or {}).get("kapi_olcusu") or 0
        if o["durum"] == "zayif" and olcu < EN_AZ_OLCU:          # etiket sorunu baskın: mimari değişikliği anlamsız
            continue
        tarif = f.tarif_yukle(o["id"]).TARIF
        denenen = _denenmis(o) | {tarif["mimari"]}
        for sira, mim in enumerate(VARYANT.get(tarif["gorev"], [])):
            if mim in denenen or varyant_tarif(tarif, mim)["model_adi"] in adlar:
                continue
            # kapıya yakın (%35-50) setler önce: yayıma girme şansı olan; sonra yayımlanmışlar, sonra ötekiler
            bant = (0 if o["durum"] == "zayif" and kapilar.BASLANGIC_ESIK <= olcu < kapilar.ESIK
                    else (1 if o["durum"] == "yayimlandi" else 2))
            c.append(((bant, sira, -olcu), o, tarif, mim))
            break                       # set başına bir koşuda tek mimari (setler arasında dağılsın)
    return sorted(c, key=lambda a: a[0])


def baslat(f, en_cok: int | None = None) -> int:
    from cekirdek import iyilestir
    bugun, calisan = iyilestir.is_durumu(f.api)
    bos = iyilestir.ek_hak(f, bugun, calisan)
    if en_cok is not None:
        bos = min(bos, en_cok)
    if bos <= 0:
        f.d.eylem(f"karşılaştırma: boş hak yok (bugün {bugun}, çalışan {calisan})")
        return 0
    try:
        bakiye = f.api.bakiye()
    except Exception:
        bakiye = None
    if bakiye is None or bakiye < EN_AZ_BAKIYE:
        f.d.eylem(f"karşılaştırma: bakiye {bakiye} < {EN_AZ_BAKIYE:g} CR ya da okunamadı, eğitim başlatılmadı")
        return 0
    n = 0
    for _, o, tarif, mim in adaylar(f):
        if n >= bos:
            break
        if not o.get("proje_acik") and hasattr(f.api, "proje_gorunurluk"):   # 12.12: olaylar yalnız açık projede sayılır
            try:
                f.api.proje_gorunurluk(o["proje_id"], "public")
                o["proje_acik"] = kq.simdi()
            except Exception as e:
                f.d.hata(f"{o['id']} proje açılamadı: {type(e).__name__} {str(e)[:120]}")
        t2 = varyant_tarif(tarif, mim)
        govde = egitim.govde(t2, o["surum_id"], t2["epok"])
        j = f.api.egitim_kuru(o["proje_id"], govde)
        for _ in range(2):
            if j.get("valid") or j.get("errors"):
                break
            f.bekle(60)
            j = f.api.egitim_kuru(o["proje_id"], govde)
        if iyilestir.sinir_dolu(j):
            f.d.eylem("karşılaştırma: 24 saatlik eğitim sınırı dolu, sonraki koşu")
            break
        tahmin = float(j.get("estimated_cr") or 0)
        k = o.setdefault("karsilastirma", {})
        if not j.get("valid"):
            k[mim] = {"durum": "gecersiz", "neden": str(j.get("errors") or "kuru koşu geçersiz")[:200], "zaman": kq.simdi()}
            continue
        if not egitim.maliyet_uygun(tahmin):
            k[mim] = {"durum": "atlandi", "neden": f"pahalı ({tahmin:.1f} CR tahmin)", "zaman": kq.simdi()}
            continue
        is_id = f.api.egitim_baslat(o["proje_id"], govde)
        tekrar = (k.get(mim) or {}).get("tekrar", 0) + (1 if (k.get(mim) or {}).get("durum") == "platform_hata" else 0)
        k[mim] = {"durum": "egitimde", "is_id": is_id, "model_adi": t2["model_adi"], "zaman": kq.simdi(), "tekrar": tekrar}
        f.d.eylem(f"{o['id']}: karşılaştırma eğitimi başladı ({mim})")
        n += 1
    return n


def _metrik(j: dict) -> dict:
    m = j.get("final_metrics") or {}
    if isinstance(m, str):
        import ast
        try:
            m = ast.literal_eval(m)
        except Exception:
            m = {}
    return m


def tablo(o: dict, tarif: dict) -> str:
    """Taban, iyileştirme ve karşılaştırma eğitimlerinin ölçü tablosu (README bölümü)."""
    gorev = tarif["gorev"]
    olcu_ad = "top-1 / sınıf ort. duyarlılığın küçüğü" if gorev == "classify" else "maske mAP@50"
    satir = []
    taban = (o.get("metrik") or {}) if not o.get("karsilastirma_gecti") else (o.get("metrik_taban") or o.get("metrik") or {})
    if taban.get("kapi_olcusu") is not None:
        satir.append((o.get("mimari_taban") or tarif["mimari"], taban.get("kapi_olcusu"), "taban"))
    iy = o.get("iyi") or {}
    if (iy.get("metrik") or {}).get("kapi_olcusu") is not None:
        satir.append((iy.get("mimari"), iy["metrik"]["kapi_olcusu"], "iyileştirme"))
    for mim, k in (o.get("karsilastirma") or {}).items():
        if (k.get("metrik") or {}).get("kapi_olcusu") is not None:
            satir.append((mim, k["metrik"]["kapi_olcusu"], "karşılaştırma"))
    if len(satir) < 2:
        return ""
    satir.sort(key=lambda s: -(s[1] or 0))
    g = "\n".join(f"| {m} | %{v * 100:.1f} | {t} |" for m, v, t in satir)
    return (f"\n\n{BOLUM}\nAynı sürüm ve aynı bölünmeyle farklı mimariler eğitildi; ölçü platform doğrulama bölümünde "
            f"{olcu_ad}.\n\n| Mimari | Ölçü | Tür |\n|---|--:|---|\n{g}\n\n"
            "Kullanılabilir model eşiği %50. Mimariler arasındaki fark küçükse sınırlayıcı etken modelden çok veridir "
            "(çözünürlük ve etiket eksikliği).\n")


def _readme_guncelle(f, o: dict, tarif: dict) -> None:
    ek = tablo(o, tarif)
    if not ek or not o.get("set_slug"):
        return
    s = f.api.set_getir(f.d.kuyruk.get("sahip", ""), o["set_slug"])
    r = s.get("readme") or ""
    if BOLUM in r:
        bas, son = r.split(BOLUM, 1)
        sonraki = son.find("\n## ")
        r = bas.rstrip() + (son[sonraki:] if sonraki >= 0 else "")
    f.api.set_readme(o["set_id"], r.rstrip() + ek)


def izle(f) -> None:
    from cekirdek import iyilestir
    for o in f.d.kuyruk["ogeler"]:
        bekleyen = [(m, k) for m, k in (o.get("karsilastirma") or {}).items() if k.get("durum") == "egitimde"]
        if not bekleyen:
            continue
        tarif = f.tarif_yukle(o["id"]).TARIF
        degisti = False
        for mim, k in bekleyen:
            try:
                j = f.api.is_getir(k["is_id"])
                st = str(j.get("status", "")).upper()
                if st in iyilestir.HATA:
                    msg, kat = str(j.get("error_message") or ""), str(j.get("error_category") or "")
                    platform = (kat == "DATA_PREP" or "No space left" in msg or "best.pt uretilmedi" in msg)
                    k.update(durum="platform_hata" if platform and k.get("tekrar", 0) < 1 else "hata",
                             neden=f"{st} {kat} {msg.split(chr(10))[-1][:100]}".strip())
                    continue
                if st not in iyilestir.BITIS:
                    continue
                t2 = varyant_tarif(tarif, mim)
                m = f._model_bul(t2["model_adi"])
                if not m:
                    continue
                f.api.model_gorunurluk(m["id"], "PRIVATE")
                from fabrika import _metrik_ozeti
                metrik = _metrik(j)
                oz = _metrik_ozeti(t2["gorev"], metrik)
                v = oz.get("kapi_olcusu")
                kart = kartlar.model_karti(t2, o["veri_ozeti"], metrik, {"cr": j.get("actual_cr")},
                                           baslangic=kapilar.baslangic_izinli(t2) and v is not None and kapilar.BASLANGIC_ESIK <= v < kapilar.ESIK)
                f.api.model_karti(m["id"], kart)
                f._atif_yaz(m["id"], t2)
                readme = kartlar.set_readme(tarif, o["veri_ozeti"], tarif["yontem"](tarif, o["veri_ozeti"]))
                gecti, _ = kapilar.degerlendir(t2["gorev"], o.get("item_sayisi"), metrik, t2["lisans"], readme, kart,
                                               esik=kapilar.esik(t2))
                k.update(durum="gecti" if gecti else "bitti", model_id=m["id"], metrik=oz, cr=j.get("actual_cr"))
                degisti = True
                onceki = (o.get("metrik") or {}).get("kapi_olcusu") or 0
                if gecti and o["durum"] == "zayif" and (v or 0) > onceki:
                    o.setdefault("metrik_taban", o.get("metrik"))
                    o.setdefault("mimari_taban", tarif["mimari"])
                    o.update(model_id=m["id"], metrik=oz, karsilastirma_gecti=mim, yayina_hazir=True)
                    f.d.bildir("iyilesti", f"Karşılaştırmada kapı geçildi: {tarif['ad']} ({mim}, %{(v or 0) * 100:.1f}); "
                                           "yayım penceresini bekliyor.", o["id"])
                elif gecti and o["durum"] == "yayimlandi":
                    k["yayina_hazir"] = True          # yayımlanmış sette kapıyı geçen ikinci mimari: ayrı model olarak açılır
                f.d.eylem(f"{o['id']}: karşılaştırma bitti ({mim} %{(v or 0) * 100:.1f})")
            except Exception as e:
                f.d.hata(f"{o['id']} karşılaştırma izleme ({mim}): {type(e).__name__} {str(e)[:150]}")
        if degisti:
            try:
                _readme_guncelle(f, o, tarif)
            except Exception as e:
                f.d.hata(f"{o['id']} karşılaştırma README: {type(e).__name__} {str(e)[:150]}")


def _yayim_onceligi(o: dict, mim: str, k: dict) -> tuple:
    """18.12: önce açık taban modelden daha iyi olan, sonra hafif (n) sürüm, sonra öteki mimariler; içte yüksek ölçü önce."""
    v = (k.get("metrik") or {}).get("kapi_olcusu") or 0
    taban = (o.get("metrik") or {}).get("kapi_olcusu") or 0
    bant = 0 if v >= taban + 0.01 else (1 if mim.startswith("yolo11n") else 2)
    return (bant, -v)


def yayimla(f) -> None:
    """Yayımlanmış setlerde kapıyı geçen ek mimariyi (gece penceresinde, günlük model yayım hakkı varsa) açar."""
    from cekirdek import pencere
    hazir = [(o, m, k) for o in f.d.kuyruk["ogeler"] if o["durum"] == "yayimlandi"
             for m, k in (o.get("karsilastirma") or {}).items() if k.get("yayina_hazir")]
    if not hazir or not f.yayim:
        return
    if SECICI:
        hazir = [a for a in hazir if _yayim_onceligi(*a)[0] < 2]
    if not hazir:
        return
    hazir.sort(key=lambda a: _yayim_onceligi(*a))
    cr = f._bugun_cr()
    if cr is None or (cr >= 100 and not pencere.SERBEST) or not pencere.pencere_icinde(f.simdi(), getattr(f, "_bugun_etiket", None)):
        f.d.eylem(f"karşılaştırma yayımı gece penceresini bekliyor: {[o['id'] + ':' + m for o, m, _ in hazir]}")
        return
    try:
        platform = f.api.bugun_model_yayin() if hasattr(f.api, "bugun_model_yayin") else 0
    except Exception:
        platform = 0
    for o, mim, k in hazir:
        if not f.d.hakki_var("model_yayin") or platform >= PLATFORM_MODEL_YAYIN:
            break
        platform += 1
        try:
            once = f._acik_modeller()
            f.api.model_gorunurluk(k["model_id"], "PUBLIC")
            f.d.artir("model_yayin")
            for x in f._kendiliginden_acilanlar(once, k["model_id"], o.get("set_id")):
                f.api.model_gorunurluk(x, "PRIVATE")
            k.pop("yayina_hazir", None)
            k["yayinda"] = kq.simdi()
            f.d.bildir("yayimlandi", f"Ek mimari açıldı: {o['id']} {mim} (%{(k['metrik'].get('kapi_olcusu') or 0) * 100:.1f}).", o["id"])
        except Exception as e:
            f.d.hata(f"{o['id']} karşılaştırma yayımı ({mim}): {type(e).__name__} {str(e)[:150]}")
