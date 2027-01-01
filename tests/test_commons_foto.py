"""31.12: Wikimedia Commons fotoğraf tarifleri (commons_foto motoru) için ağsız denetimler."""
import collections
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import tarifler  # noqa: E402
from cekirdek import egitim, kapilar, kartlar  # noqa: E402
from tarifler import commons_foto, commons_temalari  # noqa: E402


def _b(**k):
    b = {"sayfa": 1, "baslik": "File:Ornek cami 2019.jpg", "mime": "image/jpeg", "w": 1600, "h": 1200, "thumb": "x", "kullanici": "kullanici1",
         "lisans_kisa": "CC BY-SA 4.0", "lisans_url": "", "yazar": "Ayse Foto", "kategoriler": ["Ornek Mosque"], "kisit": "", "ad": ""}
    b.update(k)
    return b


class LisansVeSuzgec(unittest.TestCase):
    def test_lisans_izinli(self):
        for k, v in [("CC BY-SA 4.0", "CC-BY-SA-4.0"), ("CC BY 2.0", "CC-BY-2.0"), ("CC BY-SA 3.0", "CC-BY-SA-3.0"),
                     ("CC BY-SA 2.5", "CC-BY-SA-2.5"), ("CC BY 4.0", "CC-BY-4.0"), ("CC0", "CC0-1.0"), ("CC0 1.0", "CC0-1.0"),
                     ("Public domain", "Kamu malı"), ("PD-self", "Kamu malı"), ("CC BY-SA 3.0 de", "CC-BY-SA-3.0")]:
            self.assertEqual(commons_foto.lisans_coz(k), v, k)

    def test_lisans_yasak(self):
        for k in ["CC BY-NC 4.0", "CC BY-ND 2.0", "CC BY-NC-SA 3.0", "GFDL", "GFDL 1.2", "CC BY 1.0", "CC BY-SA 3.0 IGO",
                  "Attribution", "", None, "Copyrighted free use", "Fair use", "CC BY-SA 3.0 Unported/GFDL"]:
            self.assertIsNone(commons_foto.lisans_coz(k), k)
        # sette yasak lisans hiçbir kapıdan geçmesin
        self.assertFalse(kapilar.lisans_izinli("CC-BY-NC-SA-4.0"))
        self.assertTrue(kapilar.lisans_izinli(commons_temalari.tarif(next(iter(commons_temalari.TEMALAR)))["lisans"]))

    def test_foto_suzgeci(self):
        self.assertIsNotNone(commons_foto.uygun(_b()))
        reddedilen = [_b(mime="image/svg+xml"), _b(mime="image/tiff"), _b(w=200, h=150), _b(w=3000, h=800),
                      _b(baslik="File:Plan of the mosque.jpg"), _b(baslik="File:Map of Turkey.png"), _b(baslik="File:Logo.png"),
                      _b(kategoriler=["Maps of Turkey"]), _b(kategoriler=["Drawings of mosques"]), _b(kategoriler=["Portraits of men"]),
                      _b(kategoriler=["Deletion requests April 2020"]), _b(lisans_kisa="CC BY-NC 2.0"), _b(kisit="trademarked"),
                      _b(yazar="", kullanici=""), _b(kategoriler=["Scanned images of books"]), _b(kategoriler=["Women in Turkey"])]
        for b in reddedilen:
            self.assertIsNone(commons_foto.uygun(b), b)

    def test_yazar_yoksa_yukleyen_kullanilir(self):
        u = commons_foto.uygun(_b(yazar="Unknown"))
        self.assertTrue(u["yazar"] == "kullanici1")
        self.assertTrue(u["yazar_anahtari"].startswith("y:"))

    def test_bolum_yazar_duzeyinde(self):
        self.assertEqual(commons_foto._bolum("y:abc", "t"), commons_foto._bolum("y:abc", "t"))
        b = [commons_foto._bolum(f"y:k{i}", "x") for i in range(2000)]
        self.assertTrue(0.6 < b.count("train") / 2000 < 0.8)

    def test_istemci_kibar_ayarlar(self):
        self.assertNotIn("@", commons_foto.UA["User-Agent"])
        self.assertIn("github.com", commons_foto.UA["User-Agent"])
        self.assertEqual(commons_foto.THUMB_GENISLIK, 500)          # Wikimedia standart küçük resim genişliği
        self.assertGreaterEqual(commons_foto.API_ARALIK, 0.5)       # seri ve nazik


class Temalar(unittest.TestCase):
    def test_hepsi_sirada_ve_yuklenir(self):
        self.assertGreaterEqual(len(commons_temalari.TEMALAR), 8)
        sira = tarifler.SIRA
        self.assertTrue(set(commons_temalari.SIRADA) <= set(commons_temalari.TEMALAR))
        for tid in commons_temalari.TEMALAR:
            self.assertEqual(tid in sira, tid in commons_temalari.SIRADA, tid)
            m = tarifler.yukle(tid)
            self.assertIs(m.hazirla, commons_foto.hazirla)
            t = m.TARIF
            self.assertEqual(t["gorev"], "classify")
            self.assertEqual(t["lisans"], "CC-BY-SA-4.0")
            self.assertTrue(kapilar.lisans_izinli(t["lisans"]))
            self.assertGreaterEqual(len(t["sinif_tanimlari"]), 6, tid)
            for s in t["sinif_tanimlari"]:
                self.assertRegex(s["ad"], r"^[a-z0-9_]+$", f"{tid}: sınıf adı ASCII olmalı")
                self.assertTrue(s["tr"] and s["kategoriler"])
                for k in s["kategoriler"]:
                    self.assertTrue(k.startswith("Category:"), k)
                re.compile(s.get("yasak") or "x"); re.compile(t.get("yasak") or "x")

    def test_commons_temalari_inat_temalarindan_sonra(self):
        sira = tarifler.SIRA
        son_inat = max(i for i, x in enumerate(sira) if x.startswith("foto_"))
        for tid in commons_temalari.SIRADA:
            self.assertGreater(sira.index(tid), son_inat)
        self.assertEqual(len(sira), len(set(sira)))

    def test_sinif_adi_ve_kategori_tekrari_yok(self):
        """Bir kategori kökü iki sınıfta ya da iki temada bulunmaz; sınıf adı tema içinde tektir."""
        gorulen = {}
        for tid, tema in commons_temalari.TEMALAR.items():
            adlar = [s["ad"] for s in tema["siniflar"]]
            self.assertEqual(len(adlar), len(set(adlar)), tid)
            for s in tema["siniflar"]:
                for k in s["kategoriler"]:
                    self.assertNotIn(k, gorulen, f"{k}: {gorulen.get(k)} ve {tid}/{s['ad']}")
                    gorulen[k] = f"{tid}/{s['ad']}"

    def test_yasak_konular_yok(self):
        """Askerî silah, sağlık/tıp ve kişi/kimlik temaları yok."""
        yasak = re.compile(r"weapon|gun|firearm|military|army|\btanks?\b|missile|medical|medicine|hospital|surgical|patient|portrait|people|person|passport|"
                           r"identity|\bface\b", re.I)
        for tid, tema in commons_temalari.TEMALAR.items():
            for s in tema["siniflar"]:
                for k in s["kategoriler"]:
                    self.assertIsNone(yasak.search(k), f"{tid}/{s['ad']}: {k}")
            self.assertIsNone(yasak.search(tema["ad"]), tid)

    def test_kartlar_ve_egitim_govdesi(self):
        t = tarifler.yukle(next(iter(commons_temalari.TEMALAR))).TARIF
        s = [x["ad"] for x in t["sinif_tanimlari"][:3]]
        ozet = {"siniflar": s, "goruntu_bolum": {"train": 700, "val": 200, "test": 100}, "goruntu_toplam": 1000,
                "etiket_satiri_bolum_sinif": {"train": {s[0]: 300}}, "lisans_dagilimi": {"CC-BY-SA-4.0": 600, "CC-BY-SA-3.0": 300, "CC0-1.0": 100},
                "dusen_siniflar": []}
        r = kartlar.set_readme(t, ozet, t["yontem"](t, ozet))
        self.assertIn("Wikimedia Commons", r)
        self.assertIn("atif.csv", r)
        self.assertIn("CC-BY-SA-3.0", r)
        self.assertIn("atif", r)
        self.assertIn("BY-SA 2.0, 2.5 ve 3.0", r)                 # kartta açıkça belirtilir
        self.assertNotIn("Sentinel", r)
        self.assertNotIn("iNaturalist", r)
        k = kartlar.model_karti(t, ozet, {"top1": 0.8, "top5": 0.95, "recall": 0.7, "precision": 0.7}, {})
        self.assertIn("fotoğraf için tek bir sınıf", k)
        self.assertNotIn("Sentinel", k)
        g = egitim.govde(t, "surum", 40)
        self.assertEqual(g["hyperparams"]["imgsz"], 224)
        gecti, _ = kapilar.degerlendir("classify", 1100, {"top1": 0.7, "recall": 0.7}, t["lisans"], r, k, esik=kapilar.esik(t))
        self.assertTrue(gecti)

    def test_kategori_tarama_sahte_api(self):
        """Ağ yok: sahte istemciyle derinlik, kategori başı tavan ve çağrı bütçesi."""
        class Sahte:
            cagri = 0
            def api(self, **p):
                self.cagri += 1
                baslik = p["cmtitle"]
                if p["cmtype"] == "subcat":
                    uyeler = [{"title": f"Category:Alt{i}", "type": "subcat"} for i in range(3)] if baslik == "Category:Kok" \
                        else [{"title": f"Category:{baslik[9:]}x", "type": "subcat"}]
                elif baslik == "Category:Kok":
                    uyeler = [{"title": "File:k.jpg", "type": "file"}]
                else:
                    uyeler = [{"title": f"File:{baslik[9:]}_{i}.jpg", "type": "file"} for i in range(40)]
                return {"query": {"categorymembers": uyeler}}
        f, say = commons_foto.kategori_tara(Sahte(), ["Category:Kok"], derinlik=1, hedef=10_000, tohum="t", butce=100)
        self.assertEqual(len(f), 1 + 3 * commons_foto.KATEGORI_BASINA)       # kategori başı tavan
        self.assertNotIn("File:Alt0x_0.jpg", f)                               # derinlik sınırı
        s = Sahte()
        f2, _ = commons_foto.kategori_tara(s, ["Category:Kok"], derinlik=3, hedef=10_000, tohum="t", butce=2)
        self.assertLessEqual(s.cagri, 4)                                       # bütçe aşılmaz


if __name__ == "__main__":
    unittest.main()


def test_goruntu_denetimi_her_sinifi_tanir():
    from tarifler import commons_denetim, commons_temalari
    for tid, t in commons_temalari.TEMALAR.items():
        assert {s["ad"] for s in t["siniflar"]} == set(commons_denetim.T[tid][1]), tid


def test_goruntu_denetimi_karari():
    import numpy as np
    from tarifler.commons_denetim import karar
    p = np.array([.5, .3, .1, .1])           # 3 sınıf + 1 alakasız
    assert karar(p, 3, 0, 1) and karar(p, 3, 1, 2) and not karar(p, 3, 1, 1)
    assert not karar(np.array([.3, .1, .1, .5]), 3, 0, 1)


def test_bozuk_baslik_yalniz_kendisi_atlanir():
    class Sahte:
        def api(self, **p):
            b = p["titles"].split("|")
            if "BOZUK" in b:
                raise RuntimeError("Commons API hatası: urlparamnormal")
            return {"query": {"pages": [{"pageid": int(x), "title": x, "imageinfo": [{"mime": "image/jpeg"}]} for x in b]}}
    b = [str(i) for i in range(120)]; b[67] = "BOZUK"
    assert [x["baslik"] for x in commons_foto.bilgi_al(Sahte(), b)] == [x for x in b if x != "BOZUK"]
