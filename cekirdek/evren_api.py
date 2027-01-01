"""EVREN platform API istemcisi. Anahtar yalnız EVREN_PLATFORM_KEY ortam değişkeninden gelir; asla yazdırılmaz."""
from __future__ import annotations

import io
import os
import time
import zipfile
from pathlib import Path

import requests

try:                                    # Windows yerel testi için; Linux'ta gerekmez
    import truststore
    truststore.inject_into_ssl()
except Exception:
    pass

TABAN = "https://api.ssyz.org.tr/api/v1"



# EVREN'in kabul ettiği lisans kodları (25.11, 422 hata iletisinden). Listede olmayan (ör. ODbL-1.0) "custom" olarak
# gönderilir; gerçek lisans README ve atıf metninde yazar.
PLATFORM_LISANSLARI = {"MIT", "Apache-2.0", "CC-BY-4.0", "CC-BY-SA-4.0", "CC-BY-NC-4.0", "CC0-1.0", "custom", "unlicensed"}


def platform_lisansi(lisans: str | None) -> str:
    return lisans if lisans in PLATFORM_LISANSLARI else "custom"


class ApiHata(RuntimeError):
    pass


def _veri(r):
    d = r.json()
    return d.get("data", d) if isinstance(d, dict) else d


class EvrenApi:
    def __init__(self, anahtar: str | None = None, taban: str = TABAN):
        anahtar = anahtar or os.environ.get("EVREN_PLATFORM_KEY", "").strip()
        if not anahtar:
            raise ApiHata("EVREN_PLATFORM_KEY ortam değişkeni yok")
        self.taban = taban
        self.h = {"X-API-Key": anahtar}
        self.hj = {**self.h, "Content-Type": "application/json"}

    # -- düşük düzey ---------------------------------------------------------------------
    def _iste(self, yontem, yol, deneme=3, timeout=90, **kw):
        son = None
        for i in range(deneme):
            try:
                r = requests.request(yontem, self.taban + yol, timeout=timeout, **kw)
                if r.status_code >= 500 and i < deneme - 1:
                    time.sleep(5 * (i + 1))
                    continue
                return r
            except requests.RequestException as e:
                son = e
                time.sleep(5 * (i + 1))
        raise ApiHata(f"{yontem} {yol}: ağ hatası {type(son).__name__}")

    def _tamam(self, r, ne):
        if r.status_code >= 300:
            raise ApiHata(f"{ne}: HTTP {r.status_code} {r.text[:200]}")
        return r

    # -- depo kapısı ----------------------------------------------------------------------
    def depo_dolu_mu(self, set_id: str, surum_tag: str, bekle: int = 120) -> bool | None:
        """13.12: EVREN deposu (MinIO) doluyken eğitimler sonda "best.pt üretilmedi" ile düşüyor ve kredi kesiliyor,
        ZIP içe aktarma 200 dönüp hiç kayıt oluşturmuyor. Küçük bir dışa aktarım isteyip depoya yazılabiliyor mu bakar.
        True = dolu, False = yazabildi, None = anlaşılamadı (temkinli tarafta kalmak çağıranın işi)."""
        try:
            r = self._iste("POST", f"/datasets/{set_id}/versions/{surum_tag}/export", headers=self.h,
                           params={"format_name": "YOLO_SEG"}, deneme=1, timeout=120)
            if r.status_code >= 300:
                return None
            tid = (_veri(r) or {}).get("task_id")
            if not tid:
                return None
            son = time.time() + bekle
            while time.time() < son:
                time.sleep(5)
                s = _veri(self._iste("GET", f"/tasks/{tid}/status", headers=self.h, timeout=60))
                durum = str(s.get("state") or s.get("status") or "").upper()
                if durum in ("SUCCESS", "COMPLETED", "DONE"):
                    return False
                if durum in ("FAILURE", "FAILED", "ERROR"):
                    hata = str(s.get("error") or "")
                    return True if ("StorageFull" in hata or "No space left" in hata or "free drive" in hata) else None
        except (ApiHata, ValueError, AttributeError):
            return None
        return None

    # -- ödül/kota -----------------------------------------------------------------------
    def bugun_model_yayin(self) -> int:
        """Bugün (UTC günü; haklar 03:00 TSİ'de sıfırlanır) platformda kaç model.publish olayı oldu: puan tavanı (günde 10) fabrika dışı yayımları da sayar."""
        from datetime import datetime, timedelta, timezone
        bas = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        n, gor = 0, set()
        for sayfa in range(1, 40):
            r = self._tamam(self._iste("GET", "/activity-feed", headers=self.h, params={"page": sayfa, "page_size": 100}), "etkinlik akışı")
            L = _veri(r); L = L.get("items", []) if isinstance(L, dict) else L
            yeni = [a for a in L if a.get("id") not in gor]
            if not yeni:
                break
            for a in yeni:
                gor.add(a.get("id"))
                if a.get("verb") == "model.publish" and datetime.fromisoformat(a["created_at"].replace("Z", "+00:00")) >= bas:
                    n += 1
            if min(datetime.fromisoformat(a["created_at"].replace("Z", "+00:00")) for a in yeni) < bas:
                break
        return n

    def kazanc_ozeti(self) -> dict:
        r = self._tamam(self._iste("GET", "/billing/earning/overview", headers=self.h), "kazanç özeti")
        return _veri(r).get("stats", {})

    # -- veri seti -----------------------------------------------------------------------
    def bakiye(self) -> float:
        """Kullanılabilir CR bakiyesi (/billing/balance)."""
        r = self._tamam(self._iste("GET", "/billing/balance", headers=self.h), "bakiye")
        return float(_veri(r).get("available") or 0)

    def set_olustur(self, ad, aciklama, lisans, gorunurluk="private") -> dict:
        r = self._tamam(self._iste("POST", "/datasets", headers=self.hj, json={
            "name": ad, "modality": "VISION", "visibility": gorunurluk, "license": platform_lisansi(lisans),
            "description": aciklama}),
            "set oluşturma")
        x = _veri(r)
        return {"id": x["id"], "slug": x.get("slug")}

    def zip_yukle(self, set_id, ad, icerik: bytes, deneme=5) -> bool:
        for i in range(deneme):
            try:
                r = requests.post(f"{self.taban}/datasets/{set_id}/import", headers=self.h,
                                  files={"file": (f"{ad}.zip", icerik, "application/zip")}, timeout=(60, 900))
                son = r.text.strip().splitlines()[-1][:240] if r.text.strip() else ""
                if r.status_code == 200 and '"t": "d"' in son:
                    return True
            except requests.RequestException:
                pass
            time.sleep(30 * (i + 1))
        return False

    def ogeler(self, set_id) -> list[dict]:
        sonuc, imlec = [], None
        while True:
            p = {"limit": 200, **({"cursor": imlec} if imlec else {})}
            r = self._tamam(self._iste("GET", f"/datasets/{set_id}/items", headers=self.h, params=p, timeout=120),
                            "öğe listesi")
            j = r.json()
            sonuc += j["items"]
            imlec = j.get("next_cursor")
            if not imlec:
                return sonuc

    def surum_olustur(self, set_id, etiket, aciklama) -> dict:
        r = self._tamam(self._iste("POST", f"/datasets/{set_id}/versions", headers=self.hj, deneme=1, timeout=900,
                                   json={"version_tag": etiket, "description": aciklama}), "sürüm oluşturma")
        return _veri(r)

    def set_readme(self, set_id, metin) -> None:
        self._tamam(self._iste("PATCH", f"/datasets/{set_id}", headers=self.hj, json={"readme": metin}), "set readme")

    def set_getir(self, sahip, slug) -> dict:
        r = self._tamam(self._iste("GET", f"/datasets/{sahip}/{slug}", headers=self.h), "set getir")
        return _veri(r)

    def set_gorunurluk(self, set_id, gorunurluk) -> None:
        self._tamam(self._iste("PATCH", f"/datasets/{set_id}", headers=self.hj,
                                    json={"visibility": gorunurluk, **({"contributions_enabled": True} if gorunurluk == "public" else {})}),
                    "set görünürlüğü")

    # -- eğitim --------------------------------------------------------------------------
    def proje_gorunurluk(self, proje_id, gorunurluk) -> None:
        self._tamam(self._iste("PATCH", f"/projects/{proje_id}", headers=self.hj, json={"visibility": gorunurluk}),
                    "proje görünürlüğü")

    def proje_olustur(self, ad, aciklama) -> str:
        r = self._tamam(self._iste("POST", "/projects", headers=self.hj, json={
            "name": ad, "description": aciklama[:300], "visibility": "public"}), "proje")
        return _veri(r)["id"]

    def egitim_kuru(self, proje_id, govde) -> dict:
        r = self._iste("POST", "/training/jobs/dry-run", headers=self.hj, json=govde, params={"project_id": proje_id})
        return r.json()

    def egitim_baslat(self, proje_id, govde) -> str:
        r = self._tamam(self._iste("POST", "/training/jobs", headers=self.hj, json=govde, deneme=1, timeout=120,
                                   params={"project_id": proje_id}), "eğitim başlatma")
        return _veri(r)["id"]

    def is_getir(self, is_id) -> dict:
        r = self._tamam(self._iste("GET", f"/training/jobs/{is_id}", headers=self.h), "eğitim işi")
        return _veri(r)

    # -- model ---------------------------------------------------------------------------
    def modeller(self) -> list[dict]:
        sonuc, ofs = [], 0
        while True:
            r = self._tamam(self._iste("GET", "/models", headers=self.h,
                                       params={"limit": 100, "offset": ofs, "mine": "true"}, timeout=60), "model listesi")
            j = r.json()
            ogeler = j.get("items", j) if isinstance(j, dict) else j
            sonuc += ogeler
            if len(ogeler) < 100:
                return sonuc
            ofs += 100

    def model_gorunurluk(self, model_id, gorunurluk) -> None:
        self._tamam(self._iste("PATCH", f"/models/{model_id}/visibility", headers=self.hj,
                               json={"visibility": gorunurluk}), "model görünürlüğü")

    def model_karti(self, model_id, icerik) -> None:
        self._tamam(self._iste("PUT", f"/models/{model_id}/card", headers=self.hj, json={"content": icerik}),
                    "model kartı")

    def model_atif(self, model_id, lisans, kaynak, atif) -> int:
        return self._iste("PATCH", f"/models/{model_id}/attribution", headers=self.hj,
                          json={"license": platform_lisansi(lisans), "source_info": kaynak, "citation_text": atif}).status_code

    def model_aciklama(self, model_id, aciklama) -> None:
        self._tamam(self._iste("PATCH", f"/models/{model_id}/description", headers=self.hj,
                               json={"description": aciklama}), "model açıklaması")


def zip_parca(set_dizini: Path, bolum: str, dosyalar: list[Path]) -> bytes:
    """YOLO çokgen ZIP parçası: data.yaml + images/<bolum> + labels/<bolum>."""
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w", zipfile.ZIP_STORED) as z:
        z.write(set_dizini / "data.yaml", "data.yaml")
        for f in dosyalar:
            z.write(f, f"images/{bolum}/{f.name}")
            z.write(set_dizini / "labels" / bolum / f"{f.stem}.txt", f"labels/{bolum}/{f.stem}.txt")
    return tampon.getvalue()


def zip_parca_sinif(bolum: str, dosyalar: list[Path]) -> bytes:
    """Sınıflandırma ZIP parçası (ImageFolder): <bolum>/<sinif>/<dosya>.jpg; sınıf = dosyanın üst klasörü."""
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w", zipfile.ZIP_STORED) as z:
        for f in dosyalar:
            z.write(f, f"{bolum}/{f.parent.name}/{f.name}")
    return tampon.getvalue()
