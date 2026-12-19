"""Tarif: Akdeniz ve Ege İstilacı Deniz Türleri (Lesepsiyen) - Tür Tanıma (iNaturalist). Motor tarifler/gbif_foto.py, tema tarifler/foto_temalari.py."""
from tarifler import foto_temalari, gbif_foto

TARIF = foto_temalari.tarif("foto_istilaci_deniz")
hazirla = gbif_foto.hazirla
