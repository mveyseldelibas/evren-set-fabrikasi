"""Küme fabrikası: günlük çalışma.

Sırayla:
  a) `egitimde` olan işleri izler; biten için README + model kartı yazar, kapıları uygular, geçerse yayımlar.
  b) Bugün başlatılan yeni iş sayısı GUNLUK_YENI'den azsa sıradaki tarifi kurar, ÖZEL yükler, eğitimi başlatır.
  c) ZIP yüklemeden önce kazanç korumasını uygular (aşılmaz).
  d) durum/ozet.json ve durum/bildirim.json yazar; yalnız durum dosyalarını çakışmasız gönderir.

Ortam: EVREN_PLATFORM_KEY (zorunlu), GUNLUK_YENI (varsayılan 1, en çok 10), YAYIM (0 ise hiçbir şey yayımlanmaz),
       CI=true ise durum dosyaları git'e gönderilir.
Kullanım: python -P fabrika.py [--kuru] [--tarif ID] [--pilot N]
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK))

from cekirdek import durum as dm            # noqa: E402
from cekirdek import egitim, kapilar, kartlar, pencere  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
from cekirdek import kuyruk as kq           # noqa: E402

BOY = 300                    # ZIP parçası başına görüntü
YAYIM_CR_SINIRI = 100         # tavan dolunca yayım puan getirmez; 01.01.2027: 95 -> 100 (son yayımlar 95-99 arasında takılıyordu)
KAZANC_CR_ESIK, KAZANC_ETIKET_ESIK = 60, 300   # platform günlük etiket sayacı 300'de durur (27.11)
EN_AZ_DISK_GB = 3.0
BITIS_DURUMLARI = ("COMPLETED", "SUCCEEDED")
HATA_DURUMLARI = ("FAILED", "CANCELLED", "ERROR")


KURULUM_SURUM = "kurulum"     # 02.12: öğleden sonra kurulan setler bu GitHub sürümünde (release) gece yüklemesini bekler
KUR_EN_COK_SAKLI = 10         # 01.01.2027: saklanan kurulum bir gecenin yüklemesini aşmasın
KUR_SON_SAAT = 17             # TSİ: bundan sonra yeni kurulum başlamaz (18:30 gece koşusuyla aynı tarifi kurmasın)
KUR_SURE_SN = 280 * 60       # kurulum koşusu bu süreden sonra yeni tarife başlamaz (iş zaman aşımı 340 dk)


def _gh(*a) -> None:
    import subprocess
    subprocess.run(["gh", *a], check=True, capture_output=True, text=True)


class EgitimBekle(Exception):
    """Platformun 24 saatlik eğitim sınırı dolu: öğe hatalı değildir, sırada kalır."""


class Ertelendi(Exception):
    """CR penceresi kaçtı: öğe bekliyor kalır, yarın yeniden denenir."""


def tarif_modulu(tarif_id: str):
    import tarifler
    return tarifler.yukle(tarif_id)


class Fabrika:
    def __init__(self, api, kok: Path = KOK, hazirla=None, yayim: bool = True, gunluk_yeni: int = 1,
                 bugun: str | None = None, tarifler_kaydi=None, bekle=time.sleep, log=print, simdi=None):
        self.api, self.kok, self.yayim = api, Path(kok), yayim
        self.gunluk_yeni = max(0, min(gunluk_yeni, dm.GUNLUK_SINIR["yeni_yukleme"]))
        self.d = dm.Durum(self.kok, bugun)
        self.hazirla = hazirla                   # (tarif, dizin) -> ozet ; testlerde sahte
        self.tarif_yukle = tarifler_kaydi or tarif_modulu
        self.bekle, self.log = bekle, log
        self.simdi = simdi or (lambda: datetime.now(timezone.utc))
        self.azami_bekleme_sn = 5 * 3600   # 02.12: 18:36 koşusu 19:05te bitip 23:25e 4 sa 20 dk kalınca set ertelendi

    # ================================================================== a) eğitim izleme
    def izle(self) -> None:
        for o in kq.egitimdekiler(self.d.kuyruk):
            try:
                self._izle_bir(o)
            except Exception as e:           # tek öğenin hatası bütün koşuyu durdurmasın
                self.d.hata(f"{o['id']} izleme hatası: {type(e).__name__} {str(e)[:150]}")

    def _model_bul(self, ad):
        for _ in range(3):
            m = next((m for m in self.api.modeller() if m.get("name") == ad), None)
            if m:
                return m
            self.bekle(30)
        return None

    def _izle_bir(self, o: dict) -> None:
        tarif = self.tarif_yukle(o["id"]).TARIF
        j = self.api.is_getir(o["is_id"])
        durum = str(j.get("status", "")).upper()
        if durum in HATA_DURUMLARI:
            kq.gecis(o, "hata", neden=f"eğitim {durum}: {(j.get('error_message') or '')[:200]}")
            self.d.bildir("hata", f"Eğitim başarısız: {tarif['ad']} ({durum}).", o["id"])
            return
        if durum not in BITIS_DURUMLARI:
            self.d.eylem(f"{o['id']}: eğitim sürüyor ({durum or '?'})")
            return
        m = self._model_bul(tarif["model_adi"])
        if not m:
            self.d.eylem(f"{o['id']}: eğitim bitti ama model henüz listede yok, yarın bakılacak")
            return
        self.api.model_gorunurluk(m["id"], "PRIVATE")      # platform eğitimden sonra kendiliğinden açabiliyor
        metrik = j.get("final_metrics") or {}
        o.update(model_id=m["id"], metrik=_metrik_ozeti(tarif["gorev"], metrik), cr_gercek=j.get("actual_cr"))
        ozet = o["veri_ozeti"]
        readme = kartlar.set_readme(tarif, ozet, tarif["yontem"](tarif, ozet))
        kart = kartlar.model_karti(tarif, ozet, metrik, {"cr": j.get("actual_cr")})
        self.api.set_readme(o["set_id"], readme)
        self.api.model_karti(m["id"], kart)
        self._atif_yaz(m["id"], tarif)
        gecti, nedenler = kapilar.degerlendir(tarif["gorev"], o.get("item_sayisi"), metrik, tarif["lisans"], readme, kart,
                                              esik=kapilar.esik(tarif))
        if not gecti:
            kq.gecis(o, "zayif", neden="; ".join(nedenler))
            self.d.bildir("zayif", f"Zayıf kaldı, gizli tutuldu: {tarif['ad']} ({'; '.join(nedenler)}).", o["id"])
            return
        if not self.yayim:
            self.d.eylem(f"{o['id']}: kapılar geçildi ama YAYIM=0, yayımlanmadı")
            return
        o["yayina_hazir"] = True      # yayım CR kazandırır: pencerede yayimla_hazirlar() yapar
        self.d.eylem(f"{o['id']}: kapılar geçildi, yayım penceresini bekliyor")

    def yayimla_hazirlar(self, bekle: bool = True) -> None:
        hazir = [o for o in self.d.kuyruk["ogeler"] if o.get("yayina_hazir") and (o["durum"] == "egitimde" or (
            o["durum"] == "zayif" and ((o.get("iyi") or {}).get("durum") == "gecti" or o.get("karsilastirma_gecti"))))]
        if not hazir:
            return
        # 01.12: set açılışı ~25 CR getiriyor; gün başında yayımlamak tavanı doldurup o günün etiket puanını sıfırladı.
        # Yayım yalnız gece penceresinde (23:25-23:58 TSİ; etiket sayacı 300'ü doldurduysa 20:30'dan) ve tavan
        # dolmamışken yapılır (tavan doluysa yayım puan getirmez, ertesi geceye kalır).
        cr = self._bugun_cr()
        if cr is None or (cr >= YAYIM_CR_SINIRI and not pencere.SERBEST):
            self.d.eylem(f"yayım ertelendi (bugün CR {cr}; tavan dolu ya da okunamadı): {[o['id'] for o in hazir]}")
            return
        if not pencere.pencere_icinde(self.simdi(), getattr(self, "_bugun_etiket", None)):
            self.d.eylem(f"yayım gece penceresini bekliyor ({pencere.tsi(self.simdi()):%H:%M} TSİ): {[o['id'] for o in hazir]}")
            return
        for o in hazir:
            tarif = self.tarif_yukle(o["id"]).TARIF
            v = kapilar.metrik_degeri(tarif["gorev"], o.get("metrik"))
            if o["durum"] == "egitimde" and o.get("metrik") and (v is None or v < kapilar.esik(tarif)):   # 02.12: kapı kuralı sonradan sıkılaştıysa
                o.pop("yayina_hazir", None)
                if o.get("metrik"):
                    o["metrik"]["kapi_olcusu"] = v
                kq.gecis(o, "zayif", neden=f"yayımdan önce yeniden ölçüldü: kapı ölçüsü {v} < {kapilar.esik(tarif)}")
                self.d.bildir("zayif", f"Yayım iptal, zayıf kaldı: {tarif['ad']} (kapı ölçüsü {v}).", o["id"])
                continue
            # 01.01.2027: model yayım hakkı dolmuşsa set bekletilmez; kapıları geçen set bugün, modeli ertesi gün açılır
            if not self.d.hakki_var("model_yayin") and self.d.hakki_var("set_yayin") and not o.get("set_acildi"):
                try:
                    self._yalniz_seti_ac(o)
                except Exception as e:
                    self.d.hata(f"{o['id']} set yayım hatası: {type(e).__name__} {str(e)[:150]}")
                continue
            if not (self.d.hakki_var("model_yayin") and (o.get("set_acildi") or self.d.hakki_var("set_yayin"))):
                self.d.eylem(f"{o['id']}: günlük yayım sınırına ulaşıldı, yarına kaldı")
                continue
            try:
                tarif = self.tarif_yukle(o["id"]).TARIF
                m = next(x for x in self.api.modeller() if x["id"] == o["model_id"])
                self._yayimla(o, tarif, m)
                o.pop("yayina_hazir", None)
            except Exception as e:
                self.d.hata(f"{o['id']} yayım hatası: {type(e).__name__} {str(e)[:150]}")

    # -- başlangıç modelleri (02.12 sahip: %35-50 dürüst kartla açılır) ------------------------
    TABAN_NOT = "## Taban model hakkında not"

    def _en_iyi_model(self, o: dict, tarif: dict):
        """Taban ve (varsa) iyileştirme modelinden ölçüsü yüksek olanı: (model_id, metrik, tarif kopyası)."""
        secenek = [(o.get("model_id"), o.get("metrik"), tarif)]
        iyi = o.get("iyi") or {}
        if iyi.get("model_id") and iyi.get("metrik"):
            secenek.append((iyi["model_id"], iyi["metrik"], {**tarif, "mimari": iyi.get("mimari") or tarif["mimari"],
                                                             "model_adi": iyi.get("model_adi") or tarif["model_adi"]}))
        for mim, k in (o.get("karsilastirma") or {}).items():      # 02.12: mimari karşılaştırması
            if k.get("model_id") and k.get("metrik"):
                from cekirdek import karsilastir
                secenek.append((k["model_id"], k["metrik"], karsilastir.varyant_tarif(tarif, mim)))
        secenek = [s for s in secenek if s[0] and s[1]]
        return max(secenek, key=lambda s: kapilar.metrik_degeri(tarif["gorev"], s[1]) or 0) if secenek else None

    def baslangic_adaylari(self) -> list:
        adaylar = []
        for o in self.d.kuyruk["ogeler"]:
            if o["durum"] != "zayif" or o.get("baslangic") or not o.get("set_id"):
                continue
            tarif = self.tarif_yukle(o["id"]).TARIF
            sec = self._en_iyi_model(o, tarif)
            if not sec:
                continue
            mid, metrik, t2 = sec
            kart = kartlar.model_karti(t2, o["veri_ozeti"], metrik, {"cr": None}, baslangic=True)
            readme = kartlar.set_readme(tarif, o["veri_ozeti"], tarif["yontem"](tarif, o["veri_ozeti"]))
            if kapilar.baslangic_izinli(tarif) and kapilar.baslangic_mi(tarif["gorev"], o.get("item_sayisi"), metrik, tarif["lisans"], readme, kart):
                adaylar.append((kapilar.metrik_degeri(tarif["gorev"], metrik), o, mid, t2, kart))
        return sorted(adaylar, key=lambda a: -a[0])

    def baslangic_yayimla(self) -> None:
        if not self.yayim:
            return
        adaylar = self.baslangic_adaylari()
        if not adaylar:
            return
        cr = self._bugun_cr()
        if cr is None or (cr >= YAYIM_CR_SINIRI and not pencere.SERBEST) or not pencere.pencere_icinde(self.simdi(), getattr(self, "_bugun_etiket", None)):
            self.d.eylem(f"başlangıç modelleri gece penceresini bekliyor: {[a[1]['id'] for a in adaylar]}")
            return
        sahip = self.d.kuyruk.get("sahip", "")
        for v, o, mid, t2, kart in adaylar:
            if not self.d.hakki_var("model_yayin"):
                self.d.eylem(f"{o['id']}: günlük model yayım sınırı doldu, başlangıç modeli yarına kaldı")
                break
            try:
                once = self._acik_modeller()
                s = self.api.set_getir(sahip, o["set_slug"])
                readme = s.get("readme") or ""
                not_ = (f"\n\n{self.TABAN_NOT}\nBu setle eğitilen en iyi model ({t2['mimari']}) doğrulamada %{v * 100:.1f} "
                        "maske mAP50 aldı. Kullanılabilir model eşiği %50 olduğu için model \"başlangıç modeli\" olarak "
                        "açıldı: tek başına karar için değil, ince ayar ve karşılaştırma için. Düşük skorun ana nedeni "
                        "Sentinel-2'nin 10 m çözünürlüğü ve OpenStreetMap etiketlerinin eksikliği.\n")
                yeni = (readme.split(self.TABAN_NOT)[0].rstrip() if self.TABAN_NOT in readme else readme.rstrip()) + not_
                self.api.set_readme(o["set_id"], yeni)
                if str(s.get("visibility", "")).lower() != "public":
                    self.api.set_gorunurluk(o["set_id"], "public")
                    self.d.artir("set_yayin")
                self.api.model_karti(mid, kart)
                self._atif_yaz(mid, t2)
                self.api.model_gorunurluk(mid, "PUBLIC")
                self.d.artir("model_yayin")
                for x in self._kendiliginden_acilanlar(once, mid, o.get("set_id")):
                    self.api.model_gorunurluk(x, "PRIVATE")
                    self.d.eylem(f"kendiliğinden açılan model gizlendi: {x}")
                o["baslangic"] = {"model_id": mid, "olcu": round(v, 4), "mimari": t2["mimari"], "zaman": kq.simdi()}
                self.d.bildir("yayimlandi", f"Başlangıç modeli açıldı: {t2['ad']} (%{v * 100:.1f}, {t2['mimari']}).", o["id"])
                self.d.eylem(f"{o['id']}: başlangıç modeli yayımlandı ({mid})")
            except Exception as e:
                self.d.hata(f"{o['id']} başlangıç yayım hatası: {type(e).__name__} {str(e)[:150]}")

    # -- CR penceresi -----------------------------------------------------------------------
    def _bugun_cr(self):
        try:
            s = self.api.kazanc_ozeti()
            self._bugun_etiket = s.get("today_annotation_count")
            return s.get("today_earned_cr") or 0
        except Exception:
            return None

    def pencere_izni(self, bekle: bool = True) -> bool:
        """CR kazandıran adım şimdi yapılabilir mi? Pencere yakında açılacaksa (azami_bekleme_sn) bekler."""
        while True:
            cr = self._bugun_cr()
            if cr is None:
                self.d.eylem("kazanç özeti okunamadı; CR kazandıran adım yapılmadı")
                return False
            et = getattr(self, "_bugun_etiket", None)
            ok, neden = pencere.izinli(self.simdi(), cr, et)
            if ok:
                return True
            kalan = pencere.kalan_bekleme_sn(self.simdi(), et)
            if not bekle or kalan is None or kalan > self.azami_bekleme_sn:
                self.d.eylem(neden + "; sonraki koşuya bırakıldı")
                return False
            self.d.eylem(f"{neden}; pencereye {kalan / 60:.0f} dk var, bekleniyor")
            self.bekle(min(60.0, max(kalan, 1.0)) if kalan > 60 else max(kalan, 1.0))

    def _atif_yaz(self, model_id, tarif):
        kod = self.api.model_atif(model_id, tarif["lisans"], "; ".join(k["ad"] for k in tarif["kaynaklar"]),
                                  kartlar.atif_metni(tarif))
        if kod >= 300:       # platform lisans kodunu tanımıyorsa: genel kod
            self.api.model_atif(model_id, "CC-BY-4.0", "; ".join(k["ad"] for k in tarif["kaynaklar"]),
                                kartlar.atif_metni(tarif))
        self.api.model_aciklama(model_id, f"{tarif['ad']} - {tarif['mimari']}, {tarif.get('kaynak_kisa', 'Sentinel-2 + OpenStreetMap')}")

    def _acik_modeller(self) -> set:
        return {m["id"] for m in self.api.modeller() if str(m.get("visibility", "")).upper() == "PUBLIC"}

    def _yayinladiklarim(self) -> set:
        """Fabrikanın kendisinin açtığı modeller: bunlar hiçbir koşulda yeniden gizlenmez (18.12 hatası)."""
        s = set()
        for o in self.d.kuyruk.get("ogeler", []):
            if o.get("durum") == "yayimlandi" and o.get("model_id"):
                s.add(o["model_id"])
            if (o.get("baslangic") or {}).get("model_id"):
                s.add(o["baslangic"]["model_id"])
            s |= {k["model_id"] for k in (o.get("karsilastirma") or {}).values() if k.get("yayinda") and k.get("model_id")}
        return s

    def _kendiliginden_acilanlar(self, once: set, hedef: str, set_id) -> list:
        """Set açılınca kendiliğinden açılan ESKİ modeller. Yalnız aynı setin modelleri (kaynağı bilinmeyen de) ve fabrikanın
        kendi açtıkları hariç. 07.12'de liste gecikmesi yüzünden az önce açılan başka setin modeli gizlenmişti."""
        korunan = self._yayinladiklarim() | {hedef}
        return sorted(m["id"] for m in self.api.modeller()
                      if str(m.get("visibility", "")).upper() == "PUBLIC" and m["id"] not in once and m["id"] not in korunan
                      and m.get("source_dataset_id") in (None, set_id))

    def _yalniz_seti_ac(self, o) -> None:
        """Seti açar, modeli gizli tutar; öğe yayına hazır kalır, model hakkı gelince _yayimla() yalnız modeli açar."""
        once = self._acik_modeller()
        self.api.set_gorunurluk(o["set_id"], "public")
        o["set_acildi"] = kq.simdi()
        self.d.artir("set_yayin")
        for mid in self._kendiliginden_acilanlar(once, "", o.get("set_id")):
            self.api.model_gorunurluk(mid, "PRIVATE")
            self.d.eylem(f"kendiliğinden açılan model gizlendi: {mid}")
        self.d.eylem(f"{o['id']}: set açıldı, model yayım hakkı dolu olduğu için modeli ertesi güne kaldı")

    def _yayimla(self, o, tarif, m) -> None:
        once = self._acik_modeller()
        if not o.get("set_acildi"):
            self.api.set_gorunurluk(o["set_id"], "public")
            self.d.artir("set_yayin")
        self.api.model_gorunurluk(m["id"], "PUBLIC")
        self.d.artir("model_yayin")
        # veri seti açılınca ona bağlı ESKİ bir model de kendiliğinden açılabilir: yeni açılanlardan hedef dışını gizle
        for mid in self._kendiliginden_acilanlar(once, m["id"], o.get("set_id")):
            self.api.model_gorunurluk(mid, "PRIVATE")
            self.d.eylem(f"kendiliğinden açılan model gizlendi: {mid}")
        kq.gecis(o, "yayimlandi")
        sahip = self.d.kuyruk.get("sahip", "")
        yayin = {"tarif": o["id"], "ad": tarif["ad"], "set_id": o["set_id"], "set_slug": o.get("set_slug"),
                 "model_adi": tarif["model_adi"], "model_id": m["id"], "model_slug": m.get("slug"),
                 "metrik": o.get("metrik"), "zaman": kq.simdi(),
                 "set_url": f"https://evren.ssyz.org.tr/datasets/{sahip}/{o.get('set_slug')}" if sahip and o.get("set_slug") else None,
                 "model_url": f"https://evren.ssyz.org.tr/models/{sahip}/{m.get('slug')}" if sahip and m.get("slug") else None}
        self.d.ozet.setdefault("yayinlananlar", []).append(yayin)
        v = (o.get("metrik") or {}).get("kapi_olcusu")
        self.d.bildir("yayimlandi", f"Yayımlandı: {tarif['ad']} (ölçü %{(v or 0) * 100:.1f}, {o.get('item_sayisi')} öğe)."
                                    + (f" {yayin['model_url']}" if yayin["model_url"] else ""), o["id"])
        self.d.eylem(f"{o['id']}: yayımlandı")

    def devam_et(self) -> None:
        """Yüklenmiş ama eğitimi başlamamış (ör. maliyet ya da geçici hata) öğelerin eğitimini yeniden dener."""
        for o in [x for x in self.d.kuyruk["ogeler"] if x["durum"] == "hata" and x.get("surum_id")
                  and x.get("deneme", 0) < 1 and "eğitim maliyeti" in (x.get("neden") or "")]:
            # 30.11: yüklenmiş, sürümü olan ama kuru koşu anlık geçersiz döndüğü için eğitimi başlamamış öğe; bir kez yeniden dene
            kq.gecis(o, "yuklendi", deneme=o.get("deneme", 0) + 1)
            self.d.eylem(f"{o['id']}: eğitim yeniden deneniyor (deneme {o['deneme']})")
        for o in [x for x in self.d.kuyruk["ogeler"] if x["durum"] == "yuklendi"]:
            if not self._egitim_yeri_var():
                self.d.eylem("yüklenmiş setlerin eğitimi: eşzamanlı sınır dolu, sonraki koşu")
                break
            try:
                self._egitim_baslat(o, self.tarif_yukle(o["id"]).TARIF)
            except EgitimBekle as e:
                self.d.eylem(f"{o['id']}: {e}")
                break
            except Exception as e:
                kq.gecis(o, "hata", neden=f"{type(e).__name__}: {str(e)[:250]}")
                self.d.bildir("hata", f"Eğitim başlatılamadı: {o['id']} ({str(e)[:120]}).", o["id"])
                self.d.hata(f"{o['id']}: {type(e).__name__} {str(e)[:200]}")

    # ================================================================== c) kazanç koruması
    def kazanc_koruma_engeli(self) -> str | None:
        if pencere.SERBEST:
            return None
        try:
            s = self.api.kazanc_ozeti()
        except Exception as e:
            return f"kazanç özeti okunamadı ({type(e).__name__}); güvenli tarafta durduruldu"
        cr, et = s.get("today_earned_cr") or 0, s.get("today_annotation_count") or 0
        if cr >= 100:
            return None  # günlük tavan zaten dolu: o gün etiket puanı gelmez, yüklemenin kaybettireceği bir şey yok
        if pencere.pencere_icinde(self.simdi()):
            # 07.12: 23:25-23:58 ana penceresinde günün son etiket çalıştırması (23:07 TSİ) bitmiş olur; sayaç 300'ün
            # altında kalsa da (06.12: 294) yeni etiket gelmez. Koruma burada setleri her gece erteliyordu (05-07.12).
            return None
        if cr > KAZANC_CR_ESIK and et < KAZANC_ETIKET_ESIK:
            return f"kazanç koruması: bugün {cr} CR kazanıldı, etiket {et} < {KAZANC_ETIKET_ESIK}; yükleme yarına"
        return None

    # ================================================================== b) yeni iş
    def yeni_baslat(self, zorla_tarif: str | None = None) -> None:
        """27.11: iki aşama. Önce günün tariflerinin HEPSİ kurulur (CR getirmez, pencere beklemez), sonra pencere
        açılınca sırayla yüklenip eğitime gönderilir. Böylece bir tarifin pencere beklemesi ötekilerin kurulmasını
        geciktirmez."""
        hazir, alinan = [], set()
        try:
            # A) kurulum
            while (kq.bugun_baslayan(self.d.kuyruk, self.d.bugun) + len(hazir) < self.gunluk_yeni
                   and self.d.hakki_var("yeni_yukleme")):
                if zorla_tarif:
                    o = kq.bul(self.d.kuyruk, zorla_tarif)
                else:                   # 02.12: öğleden sonra kurulup saklananlar önce
                    bek = [x for x in self.d.kuyruk["ogeler"] if x["durum"] == "bekliyor" and x["id"] not in alinan]
                    o = next((x for x in bek if x.get("kurulum")), None) or next(iter(bek), None)
                if o is None or o["durum"] != "bekliyor" or o["id"] in alinan:
                    break
                if pencere.SERBEST and not zorla_tarif and not (o.get("kurulum") or {}).get("varlik") and pencere.tsi(self.simdi()).hour < KUR_SON_SAAT:
                    self.d.eylem("gündüz koşusu yalnız hazır kurulumları yükler; kurulum ayrı işte sürüyor")
                    break
                alinan.add(o["id"])
                if shutil.disk_usage(self.kok).free / 1e9 < EN_AZ_DISK_GB:
                    self.d.hata("disk yetersiz, yeni tarif başlatılmadı")
                    break
                self.d.artir("yeni_yukleme")
                try:
                    hazir.append((o, *self._kurulumdan(o)))
                except Exception as e:
                    self.d.artir("yeni_yukleme", -1)
                    self._tarif_hatasi(o, e)
                if zorla_tarif:
                    break
            # B) yükleme + eğitim. 01.01.2027: önce yayımlar, sonra BÜTÜN setlerin boş kaydı, en son yüklemeler:
            # ilk yükleme günün CR tavanını dolduruyor; tavandan sonra oluşturulan setin puanı yanabiliyor.
            if len(hazir) > 1 and self.pencere_izni():
                self._yayimlar()
                if not self.kazanc_koruma_engeli():
                    for o, tarif, _, ozet, _ in hazir:
                        try:
                            self._set_kaydi(o, tarif, ozet)
                        except Exception as e:           # yükleme adımı yeniden dener
                            self.d.hata(f"{o['id']} set kaydı: {type(e).__name__} {str(e)[:120]}")
                    self.gonder()
            for i, (o, tarif, calisma, ozet, readme) in enumerate(hazir):
                try:
                    self._yukle_ve_baslat(o, tarif, calisma, ozet, readme)
                    self._kurulum_sil(o)
                except Ertelendi as e:
                    for o2, *_ in hazir[i:]:
                        self.d.artir("yeni_yukleme", -1)
                        self.d.eylem(f"{o2['id']}: ertelendi ({e})")
                    return
                except Exception as e:
                    self._tarif_hatasi(o, e)
                    self._kurulum_sil(o)
                self.gonder()
        finally:
            for _, _, calisma, _, _ in hazir:
                shutil.rmtree(calisma, ignore_errors=True)

    # -- 02.12: kur-sakla (öğleden sonra kur, gece yükle) -----------------------------------
    def _kurulumdan(self, o: dict):
        """Saklanmış kurulum varsa indirir; yoksa ya da indirilemezse tarifi şimdi kurar."""
        k = o.get("kurulum") or {}
        if not k.get("varlik") or k.get("silindi"):
            return self._kur(o)
        import json
        import subprocess
        tarif = self.tarif_yukle(o["id"]).TARIF
        calisma = Path(tempfile.mkdtemp(prefix=f"set_{o['id']}_", dir=os.environ.get("FABRIKA_GECICI") or None))
        try:
            _gh("release", "download", KURULUM_SURUM, "-p", k["varlik"], "-D", str(calisma), "--clobber")
            tar = calisma / k["varlik"]
            subprocess.run(["tar", "-xf", str(tar), "-C", str(calisma)], check=True)
            tar.unlink()
            ozet = json.loads((calisma / "_ozet.json").read_text(encoding="utf-8"))
            readme = (calisma / "_readme.md").read_text(encoding="utf-8")
        except Exception as e:
            shutil.rmtree(calisma, ignore_errors=True)
            self.d.eylem(f"{o['id']}: saklı kurulum indirilemedi ({type(e).__name__}); yeniden kuruluyor")
            return self._kur(o)
        self.d.eylem(f"{o['id']}: saklı kurulum indirildi ({k['varlik']})")
        return tarif, calisma, ozet, readme

    def _kurulum_sil(self, o: dict) -> None:
        k = o.get("kurulum") or {}
        if k.get("varlik") and not k.get("silindi"):
            try:
                _gh("release", "delete-asset", KURULUM_SURUM, k["varlik"], "-y")
                k["silindi"] = kq.simdi()
            except Exception:
                pass

    def sadece_kur(self, n: int) -> int:
        """Sıradaki en çok n tarifi kurar, GitHub sürümüne saklar (CR getirmez, pencere beklemez). Kurulan sayıyı döndürür."""
        import json
        import subprocess
        t0, kurulan = time.time(), 0
        bek = [x for x in self.d.kuyruk["ogeler"] if x["durum"] == "bekliyor"]
        sakli = [x for x in bek if (x.get("kurulum") or {}).get("varlik") and not x["kurulum"].get("silindi")]
        n = min(n, KUR_EN_COK_SAKLI - len(sakli))
        self.yalniz = set()                 # yalnız dokunulan öğeler gönderilir (gündüz koşusuyla aynı anda çalışabilir)
        for o in [x for x in bek if x not in sakli]:
            if kurulan >= n or time.time() - t0 > KUR_SURE_SN or pencere.tsi(self.simdi()).hour >= KUR_SON_SAAT:
                break
            self.yalniz.add(o["id"])
            if shutil.disk_usage(self.kok).free / 1e9 < EN_AZ_DISK_GB:
                self.d.hata("disk yetersiz, kurulum durdu")
                break
            calisma = None
            try:
                tarif, calisma, ozet, readme = self._kur(o)
                (calisma / "_ozet.json").write_text(json.dumps(ozet, ensure_ascii=False, default=str), encoding="utf-8")
                (calisma / "_readme.md").write_text(readme, encoding="utf-8")
                ad = f"{o['id']}-{self.d.bugun}.tar"
                tar = Path(tempfile.gettempdir()) / ad
                subprocess.run(["tar", "-cf", str(tar), "-C", str(calisma), "--exclude=./_osm", "."], check=True)
                _gh("release", "upload", KURULUM_SURUM, str(tar), "--clobber")
                tar.unlink(missing_ok=True)
                o["kurulum"] = {"varlik": ad, "zaman": kq.simdi(), "goruntu": ozet.get("goruntu_toplam")}
                self.d.eylem(f"{o['id']}: kuruldu ve saklandı ({ozet.get('goruntu_toplam')} görüntü)")
                kurulan += 1
            except Exception as e:
                self._tarif_hatasi(o, e)
            finally:
                if calisma:
                    shutil.rmtree(calisma, ignore_errors=True)
            self.gonder()
        return kurulan

    def _egitim_yeri_var(self) -> bool:
        from cekirdek import iyilestir
        try:
            bugun, calisan = iyilestir.is_durumu(self.api)
        except Exception:
            return True
        try:
            s24 = iyilestir.son24(self.api)
        except Exception:
            s24 = 0
        return calisan < iyilestir.ESZAMANLI and bugun < iyilestir.GUNLUK_EGITIM and s24 < iyilestir.SINIR_24

    def _tarif_hatasi(self, o: dict, e: Exception) -> None:
        kq.gecis(o, "hata", neden=f"{type(e).__name__}: {str(e)[:250]}")
        self.d.bildir("hata", f"Tarif başarısız: {o['id']} ({type(e).__name__}: {str(e)[:120]}).", o["id"])
        self.d.hata(f"{o['id']}: {type(e).__name__} {str(e)[:200]}")

    def _kur(self, o: dict):
        tarif = self.tarif_yukle(o["id"]).TARIF
        calisma = Path(tempfile.mkdtemp(prefix=f"set_{o['id']}_", dir=os.environ.get("FABRIKA_GECICI") or None))
        try:
            self.d.eylem(f"{o['id']}: veri kuruluyor")
            ozet = self.hazirla(tarif, calisma)
            if ozet["goruntu_toplam"] < kapilar.EN_AZ_OGE:
                raise RuntimeError(f"yeterli görüntü üretilemedi: {ozet['goruntu_toplam']} < {kapilar.EN_AZ_OGE}")
            readme = kartlar.set_readme(tarif, ozet, tarif["yontem"](tarif, ozet))
        except BaseException:
            shutil.rmtree(calisma, ignore_errors=True)
            raise
        return tarif, calisma, ozet, readme

    def _yayimlar(self) -> None:
        self.yayimla_hazirlar(bekle=False)       # yayımlar da pencerede, yüklemeden önce (kısa sürer)
        from cekirdek import karsilastir         # 01.01.2027: ek mimariler de ÖNCE; yükleme günün CR tavanını doldurunca puanları yanıyordu
        karsilastir.yayimla(self)

    def _set_kaydi(self, o: dict, tarif: dict, ozet: dict) -> str:
        """Set kaydını bir kez açar; yüklemesi ertelenen öğe ertesi gece aynı kaydı kullanır."""
        if not o.get("set_id"):
            s = self.api.set_olustur(tarif["ad"], tarif["aciklama"], tarif["lisans"])
            o.update(set_id=s["id"], set_slug=s.get("slug"))
            self.d.eylem(f"{o['id']}: set oluşturuldu (özel)")
        o["veri_ozeti"] = ozet
        return o["set_id"]

    def _yukle_ve_baslat(self, o: dict, tarif: dict, calisma: Path, ozet: dict, readme: str) -> None:
        if not self.pencere_izni():
            raise Ertelendi("CR penceresi kaçtı; yükleme yarın gece")
        self._yayimlar()
        engel = self.kazanc_koruma_engeli()
        if engel:
            raise Ertelendi(engel)
        s = {"id": self._set_kaydi(o, tarif, ozet)}
        self._zip_yukle(o["id"], s["id"], calisma)
        self._denetle(s["id"], calisma, ozet)
        self.api.set_readme(s["id"], readme)
        v = self.api.surum_olustur(s["id"], "v1.0", "Konum kümesine göre bölünmüş ilk sürüm")
        birak = (v.get("split_config") or {}).get("unassigned")
        if birak:
            raise RuntimeError(f"atanmamış bölüm var ({birak})")
        if (v.get("item_count") or 0) < kapilar.EN_AZ_OGE:
            raise RuntimeError(f"sürüm öğe sayısı {v.get('item_count')} < {kapilar.EN_AZ_OGE}")
        kq.gecis(o, "yuklendi", surum_id=v["id"], item_sayisi=v.get("item_count"), bolum_ayari=v.get("split_config"))
        self.gonder()
        if not self._egitim_yeri_var():       # 02.12: günde 10 sete çıkınca eşzamanlı 5 eğitim sınırı dolabilir
            self.d.eylem(f"{o['id']}: eğitim sırası dolu; eğitim sonraki koşuda başlar")
            return
        try:
            self._egitim_baslat(o, tarif)
        except EgitimBekle as e:                # öğe 'yuklendi' kalır; devam_et sonraki koşuda başlatır
            self.d.eylem(f"{o['id']}: {e}")

    def _zip_yukle(self, tarif_id, set_id, dizin: Path) -> None:
        from cekirdek.evren_api import zip_parca, zip_parca_sinif
        import random
        sinif = self.tarif_yukle(tarif_id).TARIF["gorev"] == "classify"
        for b in ("train", "val", "test"):
            g = sorted((dizin / "images" / b).rglob("*.jpg"))
            random.Random(0).shuffle(g)
            for i in range(0, len(g), BOY):
                ad = f"{b}-{i:05d}"
                icerik = zip_parca_sinif(b, g[i:i + BOY]) if sinif else zip_parca(dizin, b, g[i:i + BOY])
                if not self.api.zip_yukle(set_id, ad, icerik):
                    raise RuntimeError(f"{ad} yüklenemedi")
                self.bekle(3)
        self.d.eylem(f"{tarif_id}: ZIP yükleme bitti")

    def _denetle(self, set_id, dizin: Path, ozet: dict) -> None:
        ogeler = self.api.ogeler(set_id)
        sayim = {}
        for x in ogeler:
            sayim[x.get("split")] = sayim.get(x.get("split"), 0) + 1
        yerel = {b: len(list((dizin / "images" / b).rglob("*.jpg"))) for b in ("train", "val", "test")}
        etiketsiz = sum(1 for x in ogeler if not x.get("annotation_count"))
        for b, n in yerel.items():
            pn = sayim.get(b, 0) + (sayim.get("validation", 0) if b == "val" else 0)  # platform 'val' bölümünü 'validation' adlandırıyor
            # 28.11: platform neredeyse aynı görüntüleri (ör. göl içi su) tekrar sayıp eliyor; %15'e kadar kayıp kabul
            if n and pn < 0.85 * n:
                raise RuntimeError(f"yükleme eksik: {b} yerel {n}, platform {pn}")
            if n and pn < 0.98 * n:
                self.d.eylem(f"{b}: platform {n - pn} benzer görüntüyü eledi (yerel {n}, platform {pn}); kabul edildi")
        # 05.12: tarifin bilerek tuttuğu boş (arka plan) karolar sınırdan düşülür (Open Cities 45/2244 bu yüzden düştü)
        bilerek_bos = int(ozet.get("bos_karo") or 0)
        if etiketsiz - bilerek_bos > 0.02 * max(len(ogeler), 1):
            raise RuntimeError(f"etiketsiz öğe fazla: {etiketsiz}/{len(ogeler)} (bilerek boş {bilerek_bos})")
        self.d.eylem(f"yükleme doğrulandı: platform {sayim}, yerel {yerel}, etiketsiz {etiketsiz}")

    def _egitim_baslat(self, o: dict, tarif: dict) -> None:
        from cekirdek import iyilestir
        proje = o.get("proje_id") or self.api.proje_olustur(tarif["ad"], tarif["aciklama"])   # yeniden denemede aynı proje
        o["proje_id"] = proje
        epok = tarif["epok"]
        for deneme in range(2):
            govde = egitim.govde(tarif, o["surum_id"], epok)
            j = self.api.egitim_kuru(proje, govde)
            for _ in range(4):        # 28.11/30.11: sürüm yeni oluşturulunca kuru koşu bir süre "geçersiz" (bazen hatalı) dönüyor
                if iyilestir.sinir_dolu(j):
                    raise EgitimBekle("24 saatlik eğitim sınırı dolu; eğitim sonraki koşuda başlar")
                if j.get("valid"):
                    break
                self.bekle(60)
                j = self.api.egitim_kuru(proje, govde)
            tahmin = float(j.get("estimated_cr") or 0)
            self.d.eylem(f"{o['id']}: kuru koşu epok={epok} tahmin={tahmin:.2f} CR (x{egitim.KATSAYI}={tahmin * egitim.KATSAYI:.1f})")
            if j.get("valid") and egitim.maliyet_uygun(tahmin):
                if os.environ.get("EGITIM_BASLATMA") == "1":
                    self.d.eylem(f"{o['id']}: EGITIM_BASLATMA=1, eğitim başlatılmadı")
                    return
                is_id = self.api.egitim_baslat(proje, govde)
                kq.gecis(o, "egitimde", is_id=is_id, epok=epok, tahmin_cr=tahmin)
                self.d.bildir("basladi", f"Eğitim başladı: {tarif['ad']} ({o.get('item_sayisi')} öğe, ~{tahmin * egitim.KATSAYI:.0f} CR).", o["id"])
                return
            epok = max(30, int(epok * 0.6))
        raise RuntimeError("eğitim maliyeti 30 CR sınırını aşıyor ya da kuru koşu geçersiz")

    # ================================================================== d) kapanış
    def gonder(self) -> None:
        self.d.kaydet()
        if os.environ.get("CI") == "true" and os.environ.get("DURUM_GONDER", "1") == "1":
            dm.gonder(self.kok, yalniz=getattr(self, "yalniz", None))

    def bitir(self) -> None:
        # 10.12: uyarı her koşuda değil, yalnız kalan sayısı DEĞİŞİNCE (günde 5-6 kez aynı "0 tarif" mesajı geliyordu).
        # Kuyruk boşken ne yapıldığı ve iş kalıp kalmadığı günlük özette yorumlanır (cekirdek/ozet_bildir.is_yorumu).
        kalan = kq.kalan_tarif(self.d.kuyruk)
        if kalan < 5 and self.d.ozet.get("kuyruk_uyari_kalan") != kalan:
            self.d.bildir("kuyruk", f"Kuyrukta yalnız {kalan} tarif kaldı; yenilerini ekleyin." if kalan else
                          "Tarif kuyruğu bitti. Fabrika iyileştirme ve yayıma devam ediyor; o da bitince günlük özette uyarırım.")
        self.d.ozet["kuyruk_uyari_kalan"] = kalan
        self.gonder()


def _metrik_ozeti(gorev, m: dict) -> dict:
    anahtar = ("mAP50", "mask_mAP50", "mAP50_95", "mask_mAP50_95", "top1", "top5", "precision", "recall")
    s = {k: m[k] for k in anahtar if k in m}
    s["kapi_olcusu"] = kapilar.metrik_degeri(gorev, m)
    return s


def kuru_calistir(pilot: int, tarif_id: str | None) -> int:
    """Ağda hiçbir yazma yapmaz: ilk tarifin küçük bir pilotunu kurar, nelerin yükleneceğini yazdırır."""
    import tarifler
    from cekirdek.evren_api import zip_parca, zip_parca_sinif
    k = kq.yukle(KOK / "kuyruk.json")
    kq.esitle(k, tarifler.SIRA)
    o = kq.bul(k, tarif_id) if tarif_id else (kq.sirada_bekleyen(k) or k["ogeler"][0])
    tarif = tarifler.yukle(o["id"]).TARIF
    dizin = Path(tempfile.mkdtemp(prefix=f"kuru_{o['id']}_"))
    print(f"[kuru] tarif {o['id']}: {tarif['ad']}  -> {dizin}")
    ozet = tarifler.yukle(o["id"]).hazirla(tarif, dizin, pilot=pilot)
    readme = kartlar.set_readme(tarif, ozet, tarif["yontem"](tarif, ozet))
    print(f"[kuru] özet: görüntü {ozet['goruntu_toplam']} pencere {ozet['pencere_toplam']} bölüm {ozet['goruntu_bolum']}")
    print(f"[kuru] sınıf etiketleri: {ozet['etiket_satiri_bolum_sinif']}")
    for b in ("train", "val", "test"):
        g = sorted((dizin / "images" / b).rglob("*.jpg"))
        parca = [len(g[i:i + BOY]) for i in range(0, len(g), BOY)]
        zp = (lambda x: zip_parca_sinif(b, x)) if tarif["gorev"] == "classify" else (lambda x: zip_parca(dizin, b, x))
        boyut = sum(len(zp(g[i:i + BOY])) for i in range(0, len(g), BOY)) / 1e6 if g else 0
        print(f"[kuru] YÜKLENİRDİ: set '{tarif['ad']}' (özel, lisans {tarif['lisans']}) bölüm {b}: {len(g)} görüntü, "
              f"ZIP parçaları {parca}, ~{boyut:.1f} MB")
    print(f"[kuru] YÜKLENİRDİ: sürüm v1.0, proje, eğitim {tarif['mimari']} {tarif['imgsz']} px {tarif['epok']} epok (kuru koşu >30 CR ise iptal)")
    print(f"[kuru] README uzunluğu {len(readme)} karakter; ilk satırlar:\n" + "\n".join(readme.splitlines()[:8]))
    print(f"[kuru] örnek dosyalar: {[p.name for p in sorted((dizin / 'images' / 'train').rglob('*.jpg'))[:3]]}")
    if os.environ.get("KURU_TEMIZLE", "1") == "1":
        shutil.rmtree(dizin, ignore_errors=True)
    return 0


DEPO_TEST_SET = os.environ.get("DEPO_TEST_SET", "01a23cfd-b226-7511-b3a9-aeecc354011a")   # özel Silo seti, küçük
DEPO_TEST_SURUM = os.environ.get("DEPO_TEST_SURUM", "v1.0")


def depo_kapisi(f, api) -> bool:
    """13.12 sahip: "açılana kadar eğitimleri durdur". EVREN deposu doluysa True döner (yükleme/eğitim yapılmaz).
    Yalnız durum DEĞİŞİNCE bildirir. DEPO_KAPI=0 kapıyı kapatır. Ölçülemezse (None) temkinli değil açık kalır,
    yoksa API değişince fabrika sessizce sonsuza dek durur."""
    if os.environ.get("DEPO_KAPI", "1") == "0":
        return False
    dolu = api.depo_dolu_mu(DEPO_TEST_SET, DEPO_TEST_SURUM)
    onceki = f.d.ozet.get("depo_dolu")
    if dolu is None:
        f.d.eylem("depo kapısı: depo durumu ölçülemedi, normal devam")
        return False
    if dolu != onceki:
        f.d.bildir("depo", "EVREN deposu dolu (XMinioStorageFull): yeni yükleme ve eğitim başlatılmıyor, yalnız izleniyor."
                   if dolu else "EVREN deposu yeniden yazılabilir: yükleme ve eğitimler kaldığı yerden devam ediyor.")
    f.d.ozet["depo_dolu"] = dolu
    if dolu:
        f.d.eylem("depo kapısı: EVREN deposu dolu, yükleme ve eğitim başlatma atlandı")
    return dolu


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kuru", action="store_true", help="ağda yazma yok; ilk tarifin pilotunu kur ve yazdır")
    ap.add_argument("--pilot", type=int, default=12)
    ap.add_argument("--tarif", help="yalnız bu tarifi başlat (bekliyor olmalı)")
    ap.add_argument("--kur", type=int, default=0, help="02.12: yalnız kur ve sakla (en çok N tarif); yükleme gece")
    ap.add_argument("--doldur", action="store_true", help="gün içi: izle, boş eğitim haklarını iyileştirmeyle doldur, yayımla, özet")
    a = ap.parse_args(argv)
    if a.kuru:
        return kuru_calistir(a.pilot, a.tarif)

    from cekirdek.evren_api import EvrenApi
    import tarifler
    api = EvrenApi()
    f = Fabrika(api, KOK, hazirla=lambda t, d: tarifler.yukle(t["id"]).hazirla(t, d),
                yayim=os.environ.get("YAYIM", "1") != "0",
                gunluk_yeni=int(os.environ.get("GUNLUK_YENI", "1") or 1))
    kq.esitle(f.d.kuyruk, tarifler.SIRA)
    from cekirdek import iyilestir, karsilastir
    if a.kur:
        f.sadece_kur(a.kur)
        f.bitir()
        return 0
    if depo_kapisi(f, api):     # 13.12: depo doluyken yükleme ve eğitim başlatma yok; yalnız izle ve kapat
        f.izle()
        iyilestir.izle(f)
        karsilastir.izle(f)
        f.bitir()
        return 0
    if a.doldur:            # 29.11: gün içi doldurma koşusu (izle, iyileştirme, pencere açıksa yayım, özet)
        f.izle()
        iyilestir.izle(f)
        karsilastir.izle(f)
        f.devam_et()                    # 02.12: yüklenmiş ama sıra bekleyen yeni setler karşılaştırmadan önce
        iyilestir.baslat(f)
        karsilastir.baslat(f)
        f.yayimla_hazirlar(bekle=False)
        f.baslangic_yayimla()
        karsilastir.yayimla(f)
        f.bitir()
        from cekirdek import ozet_bildir
        ozet_bildir.gonder_gerekirse(api, f)
        return 0
    f.izle()
    iyilestir.izle(f)
    karsilastir.izle(f)
    f.devam_et()
    iyilestir.baslat(f)             # 01.01.2027: pencere beklenirken eğitim hakları boş durmasın
    karsilastir.baslat(f)
    f.gonder()
    f.yeni_baslat(a.tarif)
    iyilestir.baslat(f)
    karsilastir.baslat(f)
    f.yayimla_hazirlar()
    f.baslangic_yayimla()
    karsilastir.yayimla(f)
    f.bitir()
    return 1 if f.d.hatalar and not f.d.eylemler else 0


if __name__ == "__main__":
    sys.exit(main())
