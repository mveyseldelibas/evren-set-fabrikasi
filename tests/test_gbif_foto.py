"""19.12: iNaturalist tür fotoğrafı tarifleri (gbif_foto motoru) için ağsız denetimler."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import tarifler  # noqa: E402
from cekirdek import egitim, kapilar, kartlar  # noqa: E402
from tarifler import foto_temalari, gbif_foto  # noqa: E402


class FotoTarifleri(unittest.TestCase):
    def test_hepsi_sirada_ve_yuklenir(self):
        for tid in foto_temalari.TEMALAR:
            self.assertIn(tid, tarifler.SIRA)
            m = tarifler.yukle(tid)
            self.assertIs(m.hazirla, gbif_foto.hazirla)
            t = m.TARIF
            self.assertEqual(t["gorev"], "classify")
            self.assertTrue(kapilar.lisans_izinli(t["lisans"]))
            self.assertGreaterEqual(len(t["turler"]), 10, tid)

    def test_tur_iki_sette_olmaz(self):
        gorulen = {}
        for tid, tema in foto_temalari.TEMALAR.items():
            for tur in tema["turler"]:
                self.assertNotIn(tur["bilimsel"], gorulen, f"{tur['bilimsel']}: {gorulen.get(tur['bilimsel'])} ve {tid}")
                gorulen[tur["bilimsel"]] = tid

    def test_kartlar_ve_egitim_govdesi(self):
        t = tarifler.yukle(next(iter(foto_temalari.TEMALAR))).TARIF
        s = [x["bilimsel"].replace(" ", "_") for x in t["turler"][:3]]
        ozet = {"siniflar": s, "goruntu_bolum": {"train": 700, "val": 200, "test": 100}, "goruntu_toplam": 1000,
                "etiket_satiri_bolum_sinif": {"train": {s[0]: 300}}, "lisans_dagilimi": {"CC-BY-4.0": 900, "CC0-1.0": 100},
                "ulke_ilk10": {"TR": 100}, "tr_payi": 0.1, "dusen_siniflar": []}
        r = kartlar.set_readme(t, ozet, t["yontem"](t, ozet))
        self.assertIn("via iNaturalist", r)
        self.assertIn("atif", r)
        self.assertNotIn("Sentinel", r)
        k = kartlar.model_karti(t, ozet, {"top1": 0.8, "top5": 0.95, "recall": 0.7, "precision": 0.7}, {})
        self.assertIn("fotoğraf için tek bir sınıf", k)
        self.assertNotIn("Sentinel", k)
        g = egitim.govde(t, "surum", 40)
        self.assertNotIn("sentinel2", g["hyperparams"]["tags"])
        self.assertEqual(g["hyperparams"]["imgsz"], 224)

    def test_saglik_temalari_uyari_ve_yuksek_esik(self):
        self.assertTrue(foto_temalari.SAGLIK)
        for tid in foto_temalari.TEMALAR:
            t = tarifler.yukle(tid).TARIF
            s = [x["bilimsel"].replace(" ", "_") for x in t["turler"][:2]]
            ozet = {"siniflar": s, "goruntu_bolum": {"train": 900, "val": 200}, "goruntu_toplam": 1100,
                    "etiket_satiri_bolum_sinif": {}, "dusen_siniflar": []}
            readme = kartlar.set_readme(t, ozet, t["yontem"](t, ozet))
            m = {"top1": 0.65, "recall": 0.65}
            kart = kartlar.model_karti(t, ozet, m, {})
            gecti, _ = kapilar.degerlendir("classify", 1100, m, t["lisans"], readme, kart, esik=kapilar.esik(t))
            if tid in foto_temalari.SAGLIK:
                self.assertTrue(readme.startswith("> **UYARI"), tid)
                self.assertTrue(kart.startswith("> **UYARI"), tid)
                self.assertIn("112", readme); self.assertIn("114", kart)
                self.assertFalse(gecti, tid)                      # %65 sağlık temasında yayımlanmaz
                self.assertFalse(kapilar.baslangic_izinli(t))
                self.assertTrue(kapilar.degerlendir("classify", 1100, {"top1": 0.72, "recall": 0.71}, t["lisans"], readme, kart,
                                                    esik=kapilar.esik(t))[0])
            else:
                self.assertNotIn("UYARI", readme[:50])
                self.assertTrue(gecti, tid)
                self.assertTrue(kapilar.baslangic_izinli(t))

    def test_bolum_gozlemci_duzeyinde_kararli(self):
        self.assertEqual(gbif_foto._bolum("abc", "x"), gbif_foto._bolum("abc", "x"))
        b = [gbif_foto._bolum(f"k{i}", "x") for i in range(2000)]
        self.assertTrue(0.6 < b.count("train") / 2000 < 0.8)


if __name__ == "__main__":
    unittest.main()
