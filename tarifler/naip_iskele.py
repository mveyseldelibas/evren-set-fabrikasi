"""Tarif: İskele Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 07.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "iskele", "kurallar": [{"man_made": "pier"}], "en_az_alan_m2": 20, "en_cok_alan_m2": 30000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_iskele", ad="İskele Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Kuzey Karolina, Georgia ve Ohio eyaletlerinde 0,6 m NAIP hava fotoğraflarında göl, nehir ve kıyı iskelelerinin (man_made=pier, çokgen olarak çizilenler) maskeleri. Kıyı yapılaşması izleme, kıyı kullanım izni denetimi ve su kenarı erişim envanteri için.",
    siniflar=SINIFLAR, model_adi="abd-iskele-seg-naip-yolo11s-seg",
    sinirlar=["OSM'de çizgi olarak çizilen iskeleler alınmadı; yalnız çokgenler var.",
              "Küçük özel iskeleler birkaç piksel genişliğindedir; gölge ve tekne iskeleyle karışabilir.",
              "Su seviyesi değişince görüntüdeki iskele boyu OSM çiziminden farklı olabilir."],
    bolgeler=["north-america/us/north-carolina", "north-america/us/georgia", "north-america/us/ohio"], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
