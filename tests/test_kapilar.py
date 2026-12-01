"""Başlangıç modeli kapısı testleri."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
class BaslangicTesti(unittest.TestCase):       # 02.12: %35-50 "başlangıç modeli"
    M = lambda self, v: {"mask_mAP50": v}
    UZUN = "x" * 300

    def test_aralik(self):
        from cekirdek.kapilar import baslangic_mi
        self.assertTrue(baslangic_mi("segment", 2000, self.M(0.42), "ODbL", self.UZUN, self.UZUN))
        self.assertFalse(baslangic_mi("segment", 2000, self.M(0.30), "ODbL", self.UZUN, self.UZUN))
        self.assertFalse(baslangic_mi("segment", 2000, self.M(0.55), "ODbL", self.UZUN, self.UZUN))   # normal yayım yolu

    def test_oteki_kapilar_gecerli(self):
        from cekirdek.kapilar import baslangic_mi
        self.assertFalse(baslangic_mi("segment", 800, self.M(0.42), "ODbL", self.UZUN, self.UZUN))
        self.assertFalse(baslangic_mi("segment", 2000, self.M(0.42), "CC-BY-NC-4.0", self.UZUN, self.UZUN))


class SiniflandirmaKapisiTesti(unittest.TestCase):   # 02.12: çoğunluk sınıfı top-1'i şişirmesin
    def test_kucuk_olan(self):
        from cekirdek.kapilar import metrik_degeri
        self.assertAlmostEqual(metrik_degeri("classify", {"top1": 0.785, "recall": 0.489}), 0.489)
        self.assertAlmostEqual(metrik_degeri("classify", {"top1": 0.92, "recall": 0.95}), 0.92)
        self.assertAlmostEqual(metrik_degeri("classify", {"top1": 0.7}), 0.7)
