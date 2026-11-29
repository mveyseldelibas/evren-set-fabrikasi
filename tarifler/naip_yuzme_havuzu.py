"""Tarif: Yüzme Havuzu Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "yuzme_havuzu", "kurallar": [{"leisure": "swimming_pool"}], "en_az_alan_m2": 12, "en_cok_alan_m2": 4000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_yuzme_havuzu", ad="Yüzme Havuzu Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Florida ve Arizona eyaletlerinde 0,6 m NAIP hava fotoğraflarında açık yüzme havuzlarının (leisure=swimming_pool) çokgen maskeleri. Su tüketimi, kentsel ısı ve vergi/ruhsat taraması gibi CBS işlerinde havuz envanteri için.",
    siniflar=SINIFLAR, model_adi="abd-yuzme-havuzu-seg-naip-yolo11s-seg",
    sinirlar=["Kapalı (çatı altı) havuzlar OSM'de aynı etiketle çizilmiş olabilir; görüntüde görünmezler.", "Havuz örtüsü ya da boş havuz suyun rengini değiştirir."],
    bolgeler=["north-america/us/florida", "north-america/us/arizona"], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
