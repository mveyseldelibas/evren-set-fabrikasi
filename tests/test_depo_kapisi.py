"""13.12: depo doluyken fabrika yükleme/eğitim başlatmaz; durum yalnız değişince bildirilir."""
import fabrika


class _D:
    def __init__(self):
        self.ozet, self.mesajlar, self.eylemler = {}, [], []

    def bildir(self, tur, mesaj, tarif_id=""):
        self.mesajlar.append((tur, mesaj))

    def eylem(self, metin):
        self.eylemler.append(metin)


class _F:
    def __init__(self):
        self.d = _D()


class _Api:
    def __init__(self, sonuc):
        self.sonuc = sonuc

    def depo_dolu_mu(self, set_id, surum):
        return self.sonuc


def test_dolu_durdurur_ve_bir_kez_bildirir():
    f = _F()
    assert fabrika.depo_kapisi(f, _Api(True)) is True
    assert fabrika.depo_kapisi(f, _Api(True)) is True
    assert len(f.d.mesajlar) == 1 and f.d.ozet["depo_dolu"] is True


def test_acilinca_devam_ve_bildirim():
    f = _F()
    f.d.ozet["depo_dolu"] = True
    assert fabrika.depo_kapisi(f, _Api(False)) is False
    assert len(f.d.mesajlar) == 1 and f.d.ozet["depo_dolu"] is False


def test_olculemezse_acik_kalir_bildirim_yok():
    f = _F()
    assert fabrika.depo_kapisi(f, _Api(None)) is False
    assert f.d.mesajlar == [] and "depo_dolu" not in f.d.ozet


def test_ortam_ile_kapatilir(monkeypatch):
    monkeypatch.setenv("DEPO_KAPI", "0")
    assert fabrika.depo_kapisi(_F(), _Api(True)) is False
