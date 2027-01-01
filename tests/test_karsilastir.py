"""Mimari karşılaştırması (02.12): boş eğitim hakları, gerçek ve tekrarsız eğitimlerle dolar."""
import sys
import tempfile
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_fabrika import OZET, TARIF, BUGUN, PENCERE_ICI, SahteApi  # noqa: E402
from cekirdek import karsilastir, iyilestir  # noqa: E402
from cekirdek import kuyruk as kq  # noqa: E402
import fabrika  # noqa: E402


class Api(SahteApi):
    def __init__(self, metrik, gecersiz=(), bakiye=3000.0, bugun=0, calisan=0):
        super().__init__(metrik)
        self.gecersiz, self.bakiye_, self.baslayan = set(gecersiz), bakiye, []
        self.bugun_, self.calisan_ = bugun, calisan

    def bakiye(self): return self.bakiye_
    def egitim_kuru(self, p, g):
        return {"valid": g["architecture"] not in self.gecersiz, "estimated_cr": 1.0,
                "errors": ["bilinmeyen mimari"] if g["architecture"] in self.gecersiz else None}

    def egitim_baslat(self, p, g):
        self.baslayan.append(g["architecture"])
        self.modeller_.append({"id": f"m-{g['architecture']}", "name": g["hyperparams"]["run_name"], "visibility": "PUBLIC"})
        return f"j-{g['architecture']}"

    def set_getir(self, sahip, slug): return {"readme": "# Set\n\nmetin\n", "visibility": "public"}


def kur(api, ogeler):
    kok = tempfile.mkdtemp()
    kq.kaydet(Path(kok) / "kuyruk.json", {"sahip": "abc", "ogeler": ogeler})
    f = fabrika.Fabrika(api, kok, bugun=BUGUN, tarifler_kaydi=lambda i: types.SimpleNamespace(TARIF=TARIF),
                        bekle=lambda s: None, log=lambda *a: None, simdi=PENCERE_ICI)
    return f


def oge(i, durum="zayif", olcu=0.4):
    return {"id": i, "durum": durum, "surum_id": "v", "proje_id": "p", "set_id": "s", "set_slug": "sl", "model_id": "m1",
            "veri_ozeti": OZET, "item_sayisi": 2000, "metrik": {"kapi_olcusu": olcu}}


class KarsilastirTesti(unittest.TestCase):
    def setUp(self):
        self.eski = iyilestir.is_durumu

    def tearDown(self):
        iyilestir.is_durumu = self.eski

    def _durum(self, bugun, calisan):
        iyilestir.is_durumu = lambda api: (bugun, calisan)

    def test_varyant_adi(self):
        t = karsilastir.varyant_tarif({**TARIF, "model_adi": "x-yolo11s-seg"}, "yolov8s-seg")
        self.assertEqual(t["model_adi"], "x-yolov8s-seg")
        self.assertEqual(karsilastir.varyant_tarif(TARIF, "yolo11n-seg")["model_adi"], "deneme-seg-yolo11n-seg")

    def test_bos_hak_kadar_ve_set_basina_bir(self):
        self._durum(iyilestir.GUNLUK_EGITIM - 3, 0)          # günlük sınıra 3 kaldı: 3 hak
        api = Api({"mask_mAP50": 0.3})
        f = kur(api, [oge(f"t{i}") for i in range(5)])
        self.assertEqual(karsilastir.baslat(f), 3)
        self.assertEqual(len(api.baslayan), 3)
        self.assertEqual(sum(1 for o in f.d.kuyruk["ogeler"] if o.get("karsilastirma")), 3)

    def test_tekrar_yok_ve_gecersiz_atlanir(self):
        self._durum(0, 0)
        api = Api({"mask_mAP50": 0.3}, gecersiz={"yolo11m-seg"})
        f = kur(api, [oge("t1")])
        for _ in range(6):
            karsilastir.baslat(f)
        k = f.d.kuyruk["ogeler"][0]["karsilastirma"]
        self.assertEqual(k["yolo11m-seg"]["durum"], "gecersiz")
        self.assertEqual(sorted(api.baslayan), sorted(set(api.baslayan)))       # aynı mimari iki kez yok
        self.assertNotIn("yolo11s-seg", api.baslayan)                            # taban mimari tekrarlanmaz
        self.assertEqual(len(api.baslayan), 4)

    def test_bakiye_ve_cok_zayif(self):
        self._durum(0, 0)
        self.assertEqual(karsilastir.baslat(kur(Api({}, bakiye=100), [oge("t1")])), 0)
        self.assertEqual(karsilastir.baslat(kur(Api({}), [oge("t1", olcu=0.05)])), 0)

    def test_gecen_zayif_set_yayima_girer_ve_tablo_yazilir(self):
        self._durum(0, 0)
        api = Api({"mask_mAP50": 0.56})
        f = kur(api, [oge("t1", olcu=0.45)])
        karsilastir.baslat(f)
        karsilastir.izle(f)
        o = f.d.kuyruk["ogeler"][0]
        mim = next(iter(o["karsilastirma"]))
        self.assertEqual(o["karsilastirma"][mim]["durum"], "gecti")
        self.assertTrue(o.get("yayina_hazir"))
        self.assertEqual(o["metrik_taban"]["kapi_olcusu"], 0.45)
        self.assertIn(karsilastir.BOLUM, karsilastir.tablo(o, TARIF))
        self.assertIn(("model_gorunurluk", f"m-{mim}", "PRIVATE"), api.cagrilar)   # platform açtıysa gizlenir
        f.yayimla_hazirlar(bekle=False)
        self.assertEqual(o["durum"], "yayimlandi")

    def test_oncelik_yayimlanmis_ve_uzak_setler(self):       # 12.12: haklar doldurulur, sıra korunur
        self._durum(0, 0)
        f = kur(Api({}), [oge("t2", olcu=0.25), oge("t1", durum="yayimlandi", olcu=0.55), oge("t3", olcu=0.45),
                          oge("t4", olcu=0.05)])
        sira = [o["id"] for _, o, _, _ in karsilastir.adaylar(f)]
        self.assertEqual(sira, ["t3", "t1", "t2"])                 # kapıya yakın > yayımlanmış > uzak; çok zayıf yok
        self.assertEqual(karsilastir.baslat(f), 3)


class KurSaklaTesti(unittest.TestCase):         # 02.12: öğleden sonra kur, sürümde sakla, gece indir ve yükle
    def test_kur_sakla_indir(self):
        import shutil as sh
        depo = Path(tempfile.mkdtemp())

        def sahte_gh(*a):
            if a[:2] == ("release", "upload"):
                sh.copy(a[3], depo / Path(a[3]).name)
            elif a[:2] == ("release", "download"):
                sh.copy(depo / a[4], Path(a[6]) / a[4])
            elif a[:2] == ("release", "delete-asset"):
                (depo / a[3]).unlink()
        eski = fabrika._gh
        fabrika._gh = sahte_gh
        try:
            f = kur(Api({}), [{"id": "t1", "durum": "bekliyor"}, {"id": "t2", "durum": "bekliyor"}])

            def sahte_kur(o):
                d = Path(tempfile.mkdtemp())
                (d / "images" / "train").mkdir(parents=True)
                (d / "images" / "train" / "a.jpg").write_bytes(b"x")
                return TARIF, d, {"goruntu_toplam": 1200}, "readme metni"
            f._kur = sahte_kur
            from datetime import datetime, timezone
            f.simdi = lambda: datetime(2026, 11, 24, 6, 0, tzinfo=timezone.utc)      # 09:00 TSİ: kurulum gündüz yapılır
            self.assertEqual(f.sadece_kur(1), 1)
            o = f.d.kuyruk["ogeler"][0]
            self.assertTrue((depo / o["kurulum"]["varlik"]).exists())
            self.assertNotIn("kurulum", f.d.kuyruk["ogeler"][1])
            f._kur = lambda o: (_ for _ in ()).throw(AssertionError("yeniden kurulmamalı"))
            tarif, calisma, ozet, readme = f._kurulumdan(o)
            self.assertEqual((ozet["goruntu_toplam"], readme), (1200, "readme metni"))
            self.assertTrue((calisma / "images" / "train" / "a.jpg").exists())
            f._kurulum_sil(o)
            self.assertFalse(any(depo.iterdir()))
        finally:
            fabrika._gh = eski


class GizlemeTesti(unittest.TestCase):              # 18.12: başka setin az önce açılan modeli gizlenmemeli
    def test_baska_setin_modeli_gizlenmez(self):
        api = Api({"metrics/mAP50(M)": 0.6})
        api.modeller_ += [{"id": "baska", "name": "b", "visibility": "PRIVATE", "source_dataset_id": "s2"},
                          {"id": "ayni", "name": "a", "visibility": "PRIVATE", "source_dataset_id": "s"}]
        f = kur(api, [oge("x", "yayimlandi")])
        once = f._acik_modeller()
        for m in api.modeller_:
            if m["id"] in ("baska", "ayni"):
                m["visibility"] = "PUBLIC"
        self.assertEqual(f._kendiliginden_acilanlar(once, "m1", "s"), ["ayni"])

    def test_oncelik(self):
        o = {"metrik": {"kapi_olcusu": 0.70}}
        L = [("yolov8s-seg", 0.69), ("yolo11n-seg", 0.66), ("yolo26s-seg", 0.75)]
        s = sorted(L, key=lambda a: karsilastir._yayim_onceligi(o, a[0], {"metrik": {"kapi_olcusu": a[1]}}))
        self.assertEqual([a[0] for a in s], ["yolo26s-seg", "yolo11n-seg", "yolov8s-seg"])

    def test_secici_ve_platform_siniri(self):
        api = Api({"metrics/mAP50(M)": 0.6}); api.bugun_model_yayin = lambda: 8
        o = oge("x", "yayimlandi", 0.70)
        o["karsilastirma"] = {m: {"yayina_hazir": True, "model_id": f"k-{m}", "metrik": {"kapi_olcusu": v}}
                              for m, v in (("yolov8s-seg", 0.69), ("yolo11n-seg", 0.66), ("yolo26s-seg", 0.75), ("yolo11m-seg", 0.72))}
        api.modeller_ += [{"id": f"k-{m}", "name": m, "visibility": "PRIVATE", "source_dataset_id": "s"} for m in o["karsilastirma"]]
        f = kur(api, [o]); f._bugun_cr = lambda: 10
        karsilastir.yayimla(f)
        acik = [c[1] for c in api.cagrilar if c[0] == "model_gorunurluk" and c[2] == "PUBLIC"]
        self.assertEqual(acik, ["k-yolo26s-seg", "k-yolo11m-seg"])     # platformda 8 yayım vardı: 2 hak; v8s hiç açılmaz


class PuanSirasiTesti(unittest.TestCase):          # 01.01.2027: yayımlar, CR tavanını dolduran yüklemeden ÖNCE
    def test_ek_mimari_yuklemeden_once_yayimlanir(self):
        from test_fabrika import SahteYuklemeApi, YuklemeYoluTesti
        with tempfile.TemporaryDirectory() as d:
            api = SahteYuklemeApi(bugun_cr=22, etiket=295)
            f = YuklemeYoluTesti()._kur(api, d)
            f._en = None
            o = oge("eski", "yayimlandi", 0.70)
            o["karsilastirma"] = {"yolo26s-seg": {"yayina_hazir": True, "model_id": "k1", "metrik": {"kapi_olcusu": 0.75}}}
            f.d.kuyruk["ogeler"].insert(0, o)
            api.modeller_.append({"id": "k1", "name": "k1", "visibility": "PRIVATE", "source_dataset_id": "s"})
            f.gunluk_yeni = 1
            f.yeni_baslat()
            ad = [c[0] if c[0] != "model_gorunurluk" else c for c in api.cagrilar]
            self.assertIn(("model_gorunurluk", "k1", "PUBLIC"), ad)
            self.assertLess(ad.index(("model_gorunurluk", "k1", "PUBLIC")), ad.index("set_olustur"))
            self.assertTrue(api.yuklenen)

    def test_tavan_doluysa_ek_mimari_beklesin(self):
        api = Api({})
        o = oge("x", "yayimlandi", 0.70)
        o["karsilastirma"] = {"yolo26s-seg": {"yayina_hazir": True, "model_id": "k1", "metrik": {"kapi_olcusu": 0.75}}}
        f = kur(api, [o]); f._bugun_cr = lambda: 100
        karsilastir.yayimla(f)
        self.assertFalse([c for c in api.cagrilar if c[0] == "model_gorunurluk"])
        self.assertTrue(o["karsilastirma"]["yolo26s-seg"]["yayina_hazir"])


class AyriKurulumTesti(unittest.TestCase):         # 01.01.2027: kurulum işi gündüz koşusuyla aynı anda koşabilir
    def test_eski_kopya_ilerlemeyi_ezmez(self):
        from cekirdek import durum as dm
        bizim = {"sahip": "abc", "ogeler": [{"id": "y", "durum": "yayimlandi", "karsilastirma": {"m": {"yayina_hazir": True}}},
                                            {"id": "a", "durum": "bekliyor", "kurulum": {"varlik": "a.tar", "zaman": "2"}}]}
        uzak = {"sahip": "abc", "ogeler": [{"id": "y", "durum": "yayimlandi", "karsilastirma": {"m": {"yayinda": "z"}}},
                                           {"id": "a", "durum": "bekliyor"}, {"id": "b", "durum": "bekliyor"}]}
        s = dm.yalniz_birlestir(bizim, uzak, {"a"})
        self.assertEqual([o["id"] for o in s["ogeler"]], ["y", "a", "b"])
        self.assertEqual(s["ogeler"][0]["karsilastirma"], {"m": {"yayinda": "z"}})
        self.assertEqual(s["ogeler"][1]["kurulum"]["varlik"], "a.tar")

    def test_yeni_kurulum_kaydi_korunur(self):
        eski, yeni = {"id": "a", "durum": "bekliyor"}, {"id": "a", "durum": "bekliyor", "kurulum": {"varlik": "a.tar", "zaman": "2"}}
        for b, u in ((eski, yeni), (yeni, eski)):
            self.assertIn("kurulum", kq.birlestir({"ogeler": [b]}, {"ogeler": [u]})["ogeler"][0])

    def test_sakli_siniri_ve_son_saat(self):
        from datetime import datetime, timezone
        O = [{"id": f"t{i}", "durum": "bekliyor", "kurulum": {"varlik": "v", "zaman": "1"}} for i in range(10)] + [{"id": "z", "durum": "bekliyor"}]
        f = kur(Api({}), O)
        f._kur = lambda o: (_ for _ in ()).throw(AssertionError("kurulmamalı"))
        self.assertEqual(f.sadece_kur(10), 0)
        f = kur(Api({}), [{"id": "z", "durum": "bekliyor"}]); f._kur = lambda o: (_ for _ in ()).throw(AssertionError("kurulmamalı"))
        f.simdi = lambda: datetime(2027, 1, 1, 15, 0, tzinfo=timezone.utc)      # 18:00 TSİ
        self.assertEqual(f.sadece_kur(10), 0)
        self.assertEqual(f.d.kuyruk["ogeler"][0]["durum"], "bekliyor")


class SetKaydiOnceTesti(unittest.TestCase):       # 01.01.2027: bütün set kayıtları ilk yüklemeden önce açılır
    def test_kayitlar_once_ve_tek(self):
        from test_fabrika import SahteYuklemeApi, YuklemeYoluTesti
        with tempfile.TemporaryDirectory() as d:
            sira = []

            class A(SahteYuklemeApi):
                def set_olustur(self, *a, **k): sira.append("set"); return super().set_olustur(*a, **k)
                def zip_yukle(self, *a, **k): sira.append("zip"); return super().zip_yukle(*a, **k)
            f = YuklemeYoluTesti()._kur(A(bugun_cr=22, etiket=295), d)
            f.gunluk_yeni = 2
            f.yeni_baslat()
            self.assertEqual(sira[:3], ["set", "set", "zip"])
            self.assertEqual(sira.count("set"), 2)

    def test_acilmis_set_kaydi_birlestirmede_kaybolmaz(self):
        a = {"id": "a", "durum": "bekliyor", "set_id": "s1", "kurulum": {"zaman": "1", "varlik": "x"}}
        c = {"id": "a", "durum": "bekliyor", "kurulum": {"zaman": "2", "varlik": "y"}}
        for b, u in ((a, c), (c, a)):
            r = kq.birlestir({"ogeler": [b]}, {"ogeler": [u]})["ogeler"][0]
            self.assertEqual((r["set_id"], r["kurulum"]["varlik"]), ("s1", "y"))
