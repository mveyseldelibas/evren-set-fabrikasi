"""Tarif kaydı. SIRA, kuyruğa girecek tarif kimliklerini sırasıyla verir; her kimlik tarifler/<kimlik>.py modülüdür."""
import importlib

SIRA = ['sanayi_bolgesi', 'mezarlik', 'meyve_bahcesi_ve_bag', 'sulak_alan', 'zeytinlik', 'hobi_bahcesi', 'balik_ciftligi', 'liman_marina', 'futbol_sahasi', 'insaat_alani', 'universite_kampusu', 'sera', 'gunes_enerjisi', 'maden_ocagi', 'arazi_ortusu_worldcover', 'su_gecisleri_jrc', 'yapi_islev_yukseklik_ghsl', 'urun_turu_worldcereal', 'orman', 'tarim_arazisi', 'konut_alani', 'calilik_ve_funda', 'cayir_mera', 'ciplak_kaya_ve_kum', 'kentsel_park', 'ic_su_yuzeyleri', 'hayvancilik_tesisi', 'ticari_alan', 'cop_depolama', 'kumsal', 'atiksu_aritma', 'buyuk_otopark', 'saglik_egitim_yerleskesi', 'ulasim_enerji_altyapisi', 'arazi_ortusu_siniflandirma', 'urun_turu_siniflandirma', 'naip_yuzme_havuzu', 'naip_tenis_kortu', 'akdeniz_sera', 'akdeniz_zeytinlik', 'akdeniz_liman_marina', 'akdeniz_balik_ciftligi', 'arazi_kullanimi_osm_siniflandirma', 'naip_basketbol_sahasi', 'naip_beyzbol_sahasi', 'naip_cim_saha', 'naip_atletizm_pisti', 'naip_oyun_parki', 'naip_golf_sahasi_ogeleri', 'naip_depolama_tanki', 'naip_silo', 'naip_iskele', 'naip_akaryakit_istasyonu', 'naip_otopark', 'naip_havaalani_apron', 'naip_golet', 'naip_meyve_bahcesi_bag', 'naip_mezarlik', 'naip_sera', 'naip_ahir', 'naip_ciftlik_avlusu', 'naip_kum_ve_kaya', 'naip_peron', 'naip_su_kulesi', 'naip_kopek_parki', 'naip_tribun', 'naip_kucuk_kortlar', 'naip_binicilik_alani']


def yukle(tarif_id: str):
    return importlib.import_module(f"tarifler.{tarif_id}")
