"""Tarif: Türkiye ve Çevresi Yılanları (Zehirli/Zehirsiz) - Tür Tanıma (iNaturalist). Motor tarifler/gbif_foto.py, tema tarifler/foto_temalari.py."""
from tarifler import foto_temalari, gbif_foto

TARIF = foto_temalari.tarif("foto_yilanlar")
hazirla = gbif_foto.hazirla
