"""01.01.2027: platformun kayan 24 saatlik 30 eğitim sınırı; yeni setlerin payı ve yanlış 'geçersiz' işaretleri."""
from datetime import datetime, timedelta, timezone

import pytest

import fabrika
from cekirdek import iyilestir, karsilastir
from test_fabrika import TARIF
from test_karsilastir import Api, kur, oge

DOLU = {"valid": False, "errors": ["Son 24 saat içinde en fazla 30 eğitim işi başlatılabilir (şu an 30). Lütfen daha sonra tekrar deneyin."]}


@pytest.fixture(autouse=True)
def _durum(monkeypatch):
    monkeypatch.setattr(iyilestir, "is_durumu", lambda api: (0, 0))
    monkeypatch.setattr(iyilestir, "son24", lambda api: 0)


def test_son24_kayan_pencere(monkeypatch):
    monkeypatch.undo()
    t = datetime.now(timezone.utc)
    J = [{"created_at": (t - timedelta(hours=h)).isoformat()} for h in (1, 23, 25, 40)]

    class A:
        h = {}
        def _iste(self, *a, **k): return self
        def _tamam(self, r, ad): return r
        def json(self): return {"items": J}
    assert iyilestir.son24(A()) == 2


def test_ek_hak_yeni_setlere_yer_birakir(monkeypatch):
    f = kur(Api({}), [oge("z")] + [oge(f"y{i}", "yuklendi") for i in range(7)])
    monkeypatch.setattr(iyilestir, "son24", lambda api: 20)
    assert iyilestir.ek_hak(f, 8, 0, saat=21) == 3          # 30-20-7
    bugun = iyilestir.GUNLUK_EGITIM - 8
    assert iyilestir.ek_hak(f, bugun, 0, saat=21) == 1      # 8-7
    f2 = kur(Api({}), [oge(f"b{i}", "bekliyor") for i in range(30)])
    monkeypatch.setattr(iyilestir, "son24", lambda api: 0)
    assert iyilestir.ek_hak(f2, bugun, 0, saat=5) <= 0      # gündüz: 10 hak yeni setlere
    assert iyilestir.ek_hak(f2, bugun, 0, saat=21) == 5     # gece: kalan boşa gitmez


def test_sinir_dolunca_karsilastirma_isaretlenmez():
    api = Api({"mask_mAP50": 0.3}); api.egitim_kuru = lambda p, g: DOLU
    f = kur(api, [oge("t1")])
    assert karsilastir.baslat(f) == 0
    assert not f.d.kuyruk["ogeler"][0].get("karsilastirma")


def test_eski_yanlis_isaret_yeniden_denenir():
    o = oge("t1"); o["karsilastirma"] = {"yolo11n-seg": {"durum": "gecersiz", "neden": str(DOLU["errors"])}, "yolov8s-seg": {"durum": "gecersiz", "neden": "bilinmeyen"}}
    assert "yolo11n-seg" not in karsilastir._denenmis(o) and "yolov8s-seg" in karsilastir._denenmis(o)


def test_yeni_set_hataya_dusmez_sirada_kalir():
    api = Api({}); api.proje_olustur = lambda ad, ac: "p1"; api.egitim_kuru = lambda p, g: DOLU
    o = oge("t1", "yuklendi"); o.pop("proje_id"); f = kur(api, [o]); f.devam_et()
    o = f.d.kuyruk["ogeler"][0]
    assert o["durum"] == "yuklendi" and o["proje_id"] == "p1" and not o.get("deneme")
    api.egitim_kuru = lambda p, g: {"valid": True, "estimated_cr": 1.0}; f.devam_et()
    assert f.d.kuyruk["ogeler"][0]["durum"] == "egitimde"
