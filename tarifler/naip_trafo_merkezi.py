"""Tarif: Trafo Merkezi Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 07.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "trafo_merkezi", "kurallar": [{"power": "substation"}], "en_az_alan_m2": 150, "en_cok_alan_m2": 100000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_trafo_merkezi", ad="Trafo Merkezi Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Georgia, Kuzey Karolina ve Ohio eyaletlerinde 0,6 m NAIP hava fotoğraflarında elektrik trafo merkezlerinin (power=substation) çokgen maskeleri. Açık enerji altyapısı haritacılığı, şebeke envanterinin güncellenmesi ve afet sonrası hasar taraması için.",
    siniflar=SINIFLAR, model_adi="abd-trafo-merkezi-seg-naip-yolo11s-seg",
    sinirlar=["OSM çokgeni çoğunlukla çit sınırını izler; içindeki boş alan da maskeye girer.",
              "Küçük dağıtım trafoları ve direk tipi trafolar çokgen olarak çizilmez, kapsanmaz.",
              "Çizilmemiş trafo merkezleri görüntüde arka plan sayılır."],
    bolgeler=["north-america/us/georgia", "north-america/us/north-carolina", "north-america/us/ohio"], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
