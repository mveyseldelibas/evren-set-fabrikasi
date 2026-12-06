"""Tarif: Güneş Paneli Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM). 07.12.2026."""
from functools import partial

from tarifler import naip_osm

SINIFLAR = [
    {"ad": "gunes_paneli", "kurallar": [{"power": "generator", "generator:source": "solar"},
                                        {"power": "plant", "plant:source": "solar"}],
     "en_az_alan_m2": 15, "en_cok_alan_m2": 140000},
]

TARIF = naip_osm.tarif_olustur(
    id="naip_gunes_paneli", ad="Güneş Paneli Segmentasyonu - NAIP 0,6 m hava fotoğrafı (ABD, OSM)",
    aciklama="ABD'nin Kuzey Karolina, Georgia ve Arizona eyaletlerinde 0,6 m NAIP hava fotoğraflarında güneş paneli dizilerinin ve güneş santrallerinin (power=generator + generator:source=solar, power=plant + plant:source=solar) çokgen maskeleri. Kurulu güneş gücü envanteri, çatı potansiyeli ve şebeke planlaması için.",
    siniflar=SINIFLAR, model_adi="abd-gunes-paneli-seg-naip-yolo11s-seg",
    sinirlar=["Santral çokgeni panellerin arasındaki yolları ve boşlukları da kapsayabilir.",
              "Çatı panelleri OSM'de eksik çizilmiştir; çizilmemiş paneller görüntüde arka plan sayılır.",
              "NAIP görüntüsü santral kurulmadan önce çekilmişse çokgenin altında panel görünmez."],
    bolgeler=["north-america/us/north-carolina", "north-america/us/georgia", "north-america/us/arizona"], hedef_pencere=1300,
)
hazirla = partial(naip_osm.hazirla)
