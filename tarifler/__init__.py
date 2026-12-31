"""Tarif kaydı. SIRA, kuyruğa girecek tarif kimliklerini sırasıyla verir; her kimlik tarifler/<kimlik>.py modülüdür."""
import importlib

from tarifler.commons_temalari import SIRADA as _COMMONS   # 31.12: Wikimedia Commons fotoğraf setleri (commons_foto motoru)
from tarifler.foto_temalari import TEMALAR as _FOTO   # 19.12: iNaturalist tür fotoğrafı setleri (gbif_foto motoru)

SIRA = ['sanayi_bolgesi', 'mezarlik', 'meyve_bahcesi_ve_bag', 'sulak_alan', 'zeytinlik', 'hobi_bahcesi', 'balik_ciftligi', 'liman_marina', 'futbol_sahasi', 'insaat_alani', 'universite_kampusu', 'sera', 'gunes_enerjisi', 'maden_ocagi', 'arazi_ortusu_worldcover', 'su_gecisleri_jrc', 'yapi_islev_yukseklik_ghsl', 'urun_turu_worldcereal', 'orman', 'tarim_arazisi', 'konut_alani', 'calilik_ve_funda', 'cayir_mera', 'ciplak_kaya_ve_kum', 'kentsel_park', 'ic_su_yuzeyleri', 'hayvancilik_tesisi', 'ticari_alan', 'cop_depolama', 'kumsal', 'atiksu_aritma', 'buyuk_otopark', 'saglik_egitim_yerleskesi', 'ulasim_enerji_altyapisi', 'arazi_ortusu_siniflandirma', 'urun_turu_siniflandirma', 'naip_yuzme_havuzu', 'naip_tenis_kortu', 'akdeniz_sera', 'akdeniz_zeytinlik', 'akdeniz_liman_marina', 'akdeniz_balik_ciftligi', 'arazi_kullanimi_osm_siniflandirma', 'naip_depolama_tanki', 'naip_silo', 'naip_akaryakit_istasyonu', 'naip_otopark', 'naip_havaalani_apron', 'naip_golet', 'naip_meyve_bahcesi_bag', 'naip_mezarlik', 'naip_sera', 'naip_ahir', 'yangin_izi',
        # 19.12 sahip 'hepsini yap': iNaturalist tür fotoğrafı setleri (uzaktan algılama dışı, gbif_foto motoru)
        *_FOTO,
        # 31.12 sahip 'uydu ve doğa dışında apayrı konular': Wikimedia Commons nesne/yapı/araç fotoğrafı setleri (iNaturalist'ten sonra)
        *_COMMONS]


def yukle(tarif_id: str):
    return importlib.import_module(f"tarifler.{tarif_id}")
