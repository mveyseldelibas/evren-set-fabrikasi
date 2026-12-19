"""Boş günlük eğitim haklarını gerekçeli iyileştirme eğitimiyle doldurur (29.11, sahip: "boş kalanları her gün otomatik doldur").

Kurallar:
  - Platform günde 20 eğitim bitişini puanlar ve aynı anda en çok 5 eğitim çalıştırır; fabrika yeni setlere ~10 kullanır.
  - Aday: kapıyı geçemeyen ('zayif') set, daha önce iyileştirme denenmemiş (kuyrukta 'iyi' yok ve platformda
    <model_adi>-v2 ya da yolo11m sürümü yok). Set başına EN ÇOK BİR deneme.
  - Gerekçe: aynı veri, bir boy büyük mimari (yolo11s -> yolo11m). Kapıya en yakın setler önce.
  - Geçerse (kapı %50) set ve model fabrikanın olağan yayım akışına girer (pencerede, kartlı).
"""
from __future__ import annotations

import copy
from datetime import datetime, timedelta, timezone

from cekirdek import egitim, kapilar, kartlar
from cekirdek import kuyruk as kq

GUNLUK_EGITIM = 20
EN_AZ_OLCU = 0.20       # bunun altındaki setlerde büyük mimari kapıyı geçirmez; denenmez
ESZAMANLI = 5
BITIS = {"COMPLETED", "SUCCEEDED", "FINISHED", "DONE"}
HATA = {"FAILED", "ERROR", "CANCELLED", "CANCELED"}
CALISAN = {"QUEUED", "PENDING", "RUNNING", "STARTING", "PROVISIONING", "IN_PROGRESS"}


def _tsi_gun(s: str) -> str:
    try:
        t = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return ""
    return (t.astimezone(timezone.utc) + timedelta(hours=3)).date().isoformat()


def is_durumu(api) -> tuple[int, int]:
    """(bugün TSİ'de başlayan eğitim, şu an çalışan eğitim)"""
    j = api._tamam(api._iste("GET", "/training/jobs", headers=api.h, params={"limit": 80}), "eğitim listesi").json()
    J = j.get("items", j) if isinstance(j, dict) else j
    bugun = (datetime.now(timezone.utc) + timedelta(hours=3)).date().isoformat()
    return (sum(1 for x in J if _tsi_gun(x.get("created_at", "")) == bugun),
            sum(1 for x in J if str(x.get("status", "")).upper() in CALISAN))


def buyut(tarif: dict) -> dict:
    t = copy.deepcopy(tarif)
    t["mimari"] = t["mimari"].replace("yolo11s", "yolo11m")
    t["model_adi"] = t["model_adi"].replace("yolo11s", "yolo11m") if "yolo11s" in t["model_adi"] else t["model_adi"] + "-m"
    return t


def baslat(f, en_cok: int | None = None) -> int:
    """Boş hak kadar iyileştirme eğitimi başlatır; başlatılan sayıyı döndürür."""
    bugun, calisan = is_durumu(f.api)
    bos = min(GUNLUK_EGITIM - bugun, ESZAMANLI - calisan)
    if en_cok is not None:
        bos = min(bos, en_cok)
    if bos <= 0:
        f.d.eylem(f"iyileştirme: boş hak yok (bugün {bugun}, çalışan {calisan})")
        return 0
    adlar = {m.get("name") for m in f.api.modeller()}
    aday = []
    for o in f.d.kuyruk["ogeler"]:
        if o["durum"] != "zayif" or o.get("iyi") or not o.get("surum_id") or not o.get("proje_id"):
            continue
        t = f.tarif_yukle(o["id"]).TARIF
        if f"{t['model_adi']}-v2" in adlar or buyut(t)["model_adi"] in adlar:
            o["iyi"] = {"durum": "onceden_denendi"}
            continue
        olcu = (o.get("metrik") or {}).get("kapi_olcusu") or 0
        if olcu < EN_AZ_OLCU:
            continue
        aday.append((olcu, o, t))
    aday.sort(key=lambda a: -a[0])
    n = 0
    for olcu, o, t in aday[:bos]:
        t2 = buyut(t)
        govde = egitim.govde(t2, o["surum_id"], t2["epok"])
        j = f.api.egitim_kuru(o["proje_id"], govde)
        for _ in range(3):
            if j.get("valid") or j.get("errors"):
                break
            f.bekle(60)
            j = f.api.egitim_kuru(o["proje_id"], govde)
        tahmin = float(j.get("estimated_cr") or 0)
        if not (j.get("valid") and egitim.maliyet_uygun(tahmin)):
            o["iyi"] = {"durum": "atlandi", "neden": f"kuru koşu geçersiz ya da pahalı ({tahmin:.1f} CR)", "zaman": kq.simdi()}
            continue
        is_id = f.api.egitim_baslat(o["proje_id"], govde)
        o["iyi"] = {"durum": "egitimde", "is_id": is_id, "mimari": t2["mimari"], "model_adi": t2["model_adi"],
                    "onceki_olcu": olcu, "zaman": kq.simdi()}
        f.d.eylem(f"{o['id']}: iyileştirme eğitimi başladı ({t2['mimari']}, önceki ölçü %{olcu * 100:.1f})")
        n += 1
    return n


def izle(f) -> None:
    for o in f.d.kuyruk["ogeler"]:
        iy = o.get("iyi") or {}
        if iy.get("durum") != "egitimde":
            continue
        try:
            j = f.api.is_getir(iy["is_id"])
            st = str(j.get("status", "")).upper()
            if st in HATA:
                iy.update(durum="hata", neden=st)
                continue
            if st not in BITIS:
                continue
            t = f.tarif_yukle(o["id"]).TARIF
            t2 = buyut(t)
            m = f._model_bul(t2["model_adi"])
            if not m:
                continue
            f.api.model_gorunurluk(m["id"], "PRIVATE")
            from fabrika import _metrik_ozeti
            metrik = j.get("final_metrics") or {}
            if isinstance(metrik, str):
                import ast
                try:
                    metrik = ast.literal_eval(metrik)
                except Exception:
                    metrik = {}
            oz = _metrik_ozeti(t2["gorev"], metrik)
            kart = kartlar.model_karti(t2, o["veri_ozeti"], metrik, {"cr": j.get("actual_cr")})
            f.api.model_karti(m["id"], kart)
            f._atif_yaz(m["id"], t2)
            readme = kartlar.set_readme(t, o["veri_ozeti"], t["yontem"](t, o["veri_ozeti"]))
            gecti, nedenler = kapilar.degerlendir(t2["gorev"], o.get("item_sayisi"), metrik, t2["lisans"], readme, kart,
                                                  esik=kapilar.esik(t2))
            iy.update(durum="gecti" if gecti else "zayif", model_id=m["id"], metrik=oz)
            if gecti:
                o.update(model_id=m["id"], metrik=oz)
                o["yayina_hazir"] = True
                f.d.bildir("iyilesti", f"İyileştirme kapıyı geçti: {t['ad']} (%{(oz.get('kapi_olcusu') or 0) * 100:.1f}); yayım penceresini bekliyor.", o["id"])
            else:
                f.d.eylem(f"{o['id']}: iyileştirme de zayıf (%{(oz.get('kapi_olcusu') or 0) * 100:.1f})")
        except Exception as e:
            f.d.hata(f"{o['id']} iyileştirme izleme: {type(e).__name__} {str(e)[:150]}")
