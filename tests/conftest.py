import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))


@pytest.fixture(autouse=True)
def eski_gece_siniri(monkeypatch):
    """Eski testler gece sınırlı davranışı (EVREN_GECE_SINIRI=1) sınar; serbest davranışın testleri SERBEST'i kendisi açar."""
    import fabrika
    from cekirdek import pencere
    monkeypatch.setattr(pencere, "SERBEST", False)
    monkeypatch.setattr(fabrika, "EN_AZ_DISK_GB", 0)      # testler bu bilgisayarın boş diskine bağlı olmasın
