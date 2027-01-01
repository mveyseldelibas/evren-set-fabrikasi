"""01.01.2027: gece sınırı kalktı (CR tavanı puanı kesmiyor)."""
import tempfile
from datetime import datetime, timezone

import pytest

from cekirdek import karsilastir, pencere
import test_fabrika as tf
from test_karsilastir import Api, kur, oge

OGLEN = lambda: datetime(2026, 11, 24, 9, 0, tzinfo=timezone.utc)      # 12:00 TSİ


@pytest.fixture(autouse=True)
def serbest(eski_gece_siniri, monkeypatch):
    monkeypatch.setattr(pencere, "SERBEST", True)


def test_her_an_izinli():
    assert pencere.izinli(OGLEN(), 0)[0] and pencere.izinli(OGLEN(), 250, 10)[0]
    assert pencere.pencere_icinde(OGLEN()) and pencere.kalan_bekleme_sn(OGLEN()) == 0


def test_tavan_doluyken_gunduz_yayimlar():
    o = oge("x", "yayimlandi", 0.70)
    o["karsilastirma"] = {"yolo26s-seg": {"yayina_hazir": True, "model_id": "k1", "metrik": {"kapi_olcusu": 0.75}}}
    api = Api({})
    api.modeller_.append({"id": "k1", "name": "k1", "visibility": "PRIVATE", "source_dataset_id": "s"})
    f = kur(api, [o]); f._bugun_cr = lambda: 110; f.simdi = OGLEN
    karsilastir.yayimla(f)
    assert ("model_gorunurluk", "k1", "PUBLIC") in [tuple(c[:3]) for c in api.cagrilar]


def test_gunduz_yalniz_hazir_kurulum_yuklenir():
    with tempfile.TemporaryDirectory() as d:
        api = tf.SahteYuklemeApi(bugun_cr=110, etiket=10)
        f = tf.YuklemeYoluTesti()._kur(api, d)
        f.simdi = OGLEN; f.gunluk_yeni = 2
        f.yeni_baslat()
        assert api.yuklenen == []                                # saklı kurulum yok: gündüz kurmaz
        f.d.kuyruk["ogeler"][0]["kurulum"] = {"varlik": "a.tar", "zaman": "1"}
        f._kurulumdan = f._kur; f._kurulum_sil = lambda o: None
        f.yeni_baslat()
        assert api.yuklenen and f.d.kuyruk["ogeler"][0]["durum"] == "egitimde"
        assert f.d.kuyruk["ogeler"][1]["durum"] == "bekliyor"
