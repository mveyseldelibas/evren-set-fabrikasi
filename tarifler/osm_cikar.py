"""OpenStreetMap (Geofabrik Türkiye dökümü, ODbL) içinden etiket kurallarıyla çokgen çıkarır.

Sınıf tanımı: {"ad": "mezarlik", "kurallar": [{"landuse": "cemetery"}, ...], "en_az_alan_m2": 10000}
 - kurallar listesi VEYA ilişkisidir; bir kuralın içindeki anahtarlar VE ilişkisidir; değer "*" = herhangi bir değer.
 - Bir çokgen birden çok sınıfa uyarsa listedeki ilk sınıf kazanır.
 - Askerî ve hassas nesneler (military=*, landuse=military, amenity=prison, ...) her zaman dışlanır.

Hızlandırma: PATH'te osmium-tool varsa önce `osmium tags-filter` ile küçük bir PBF üretilir; yoksa
döküm doğrudan pyosmium ile okunur (yavaş ama aynı sonuç).
"""
from __future__ import annotations

import hashlib
import os
import pickle
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np

KOK = Path(__file__).resolve().parent.parent
VARSAYILAN_PBF = KOK / "veri" / "turkey-latest.osm.pbf"
GEOFABRIK_URL = "https://download.geofabrik.de/europe/turkey-latest.osm.pbf"
ALAN_PROJ = "+proj=aea +lat_1=36 +lat_2=42 +lat_0=39 +lon_0=35 +datum=WGS84 +units=m +no_defs"

DISLANAN_ETIKETLER = ("military", "military_service")
DISLANAN_DEGERLER = (("landuse", "military"), ("amenity", "prison"), ("amenity", "police"), ("amenity", "embassy"),
                     ("barrier", "border_control"), ("man_made", "surveillance"), ("access", "military"),
                     ("landuse", "prison"))


def pbf_yolu() -> Path:
    return Path(os.environ.get("OSM_PBF") or VARSAYILAN_PBF)


def hassas_mi(t) -> bool:
    if any(t.get(k) is not None for k in DISLANAN_ETIKETLER):
        return True
    return any(t.get(k) == v for k, v in DISLANAN_DEGERLER)


def kural_uyar(t, kurallar) -> bool:
    for kural in kurallar:
        if all((t.get(k) is not None) if v == "*" else (t.get(k) == v) for k, v in kural.items()):
            return True
    return False


def sinif_bul(t, siniflar) -> int | None:
    for i, s in enumerate(siniflar):
        if kural_uyar(t, s["kurallar"]):
            return i
    return None


def _filtre_ifadeleri(siniflar) -> list[str]:
    """osmium tags-filter için: her kuralın ilk koşulu (VE koşulları sonradan Python'da denetlenir)."""
    ifade = set()
    for s in siniflar:
        for kural in s["kurallar"]:
            k, v = next(iter(kural.items()))
            ifade.add(f"nwr/{k}" if v == "*" else f"nwr/{k}={v}")
    return sorted(ifade)


def _on_filtre(pbf: Path, siniflar, hedef_dizin: Path, log=print) -> Path:
    arac = shutil.which("osmium")
    if not arac:
        return pbf
    hedef_dizin.mkdir(parents=True, exist_ok=True)
    cikis = hedef_dizin / "on_filtre.osm.pbf"
    komut = [arac, "tags-filter", str(pbf), *_filtre_ifadeleri(siniflar), "-o", str(cikis), "--overwrite"]
    t0 = time.time()
    subprocess.run(komut, check=True)
    log(f"osmium tags-filter: {cikis.stat().st_size / 1e6:.0f} MB, {time.time() - t0:.0f} sn")
    return cikis


def cikar(pbf: Path, siniflar, calisma_dizini: Path, log=print) -> list[dict]:
    """[{id, geom (shapely, WGS84), sinif (indeks), alan_m2, ad}] döndürür; alan süzgeci uygulanmış."""
    import osmium
    import shapely
    from pyproj import Transformer
    from shapely import wkb

    kaynak = _on_filtre(pbf, siniflar, calisma_dizini, log)
    ham, t0, n = [], time.time(), 0
    arac = shutil.which("osmium")
    if arac:
        # 25.11: GitHub runner'da pyosmium with_areas Türkiye dökümünde segfault verdi. osmium-tool'un kendi
        # çokgen kurucusu (export) hem daha hızlı hem sağlam: GeoJSONSeq satırlarını shapely ile oku.
        import json
        from shapely.geometry import shape
        cikis = calisma_dizini / "alanlar.geojsonseq"
        subprocess.run([arac, "export", str(kaynak), "-f", "geojsonseq", "--geometry-types=polygon",
                        "-a", "type,id", "-o", str(cikis), "--overwrite"], check=True)
        with open(cikis, encoding="utf-8") as f:
            for satir in f:
                satir = satir.strip().lstrip("\x1e")
                if not satir:
                    continue
                o = json.loads(satir)
                n += 1
                t = o.get("properties") or {}
                si = sinif_bul(t, siniflar)
                if si is None or hassas_mi(t):
                    continue
                try:
                    g = shape(o["geometry"])
                except Exception:
                    continue
                if g.is_empty:
                    continue
                if not g.is_valid:
                    g = shapely.make_valid(g)
                tur = str(t.get("@type", "way"))
                ham.append({"id": ("w" if tur.startswith("w") else "r") + str(t.get("@id", n)), "geom": g, "sinif": si,
                            "ad": t.get("name")})
        log(f"OSM (osmium export): {n} alan tarandı, {len(ham)} aday, {time.time() - t0:.0f} sn")
    anahtarlar = sorted({k for s in siniflar for kural in s["kurallar"] for k in kural})
    fp = [] if arac else osmium.FileProcessor(str(kaynak)).with_areas(osmium.filter.KeyFilter(*anahtarlar))
    fab = osmium.geom.WKBFactory()
    for o in fp:
        if not o.is_area():
            continue
        n += 1
        t = o.tags
        si = sinif_bul(t, siniflar)
        if si is None or hassas_mi(t):
            continue
        try:
            g = wkb.loads(fab.create_multipolygon(o), hex=True)
        except Exception:
            continue
        if g.is_empty:
            continue
        if not g.is_valid:
            g = shapely.make_valid(g)
        ham.append({"id": ("w" if o.from_way() else "r") + str(o.orig_id()), "geom": g, "sinif": si,
                    "ad": t.get("name")})
    log(f"OSM: {n} alan tarandı, {len(ham)} aday, {time.time() - t0:.0f} sn")
    ileri = Transformer.from_crs(4326, ALAN_PROJ, always_xy=True)
    geoms = np.array([h["geom"] for h in ham], dtype=object)
    m = shapely.transform(geoms, lambda a: np.column_stack(ileri.transform(a[:, 0], a[:, 1])))
    alan = shapely.area(m)
    son = []
    for h, a in zip(ham, alan):
        s = siniflar[h["sinif"]]
        if a < s.get("en_az_alan_m2", 0) or a > s.get("en_cok_alan_m2", 1e12):
            continue
        h["alan_m2"] = float(a)
        son.append(h)
    return son


def _imza(siniflar, pbf: Path) -> str:
    st = pbf.stat()
    ham = repr([(s["ad"], s["kurallar"], s.get("en_az_alan_m2"), s.get("en_cok_alan_m2")) for s in siniflar])
    return hashlib.sha1(f"{ham}|{st.st_size}|{int(st.st_mtime)}".encode()).hexdigest()[:12]


def bolge_pbf(bolge: str, log=print) -> Path:
    """Geofabrik bölge yolu (ör. "europe/greece") için döküm dosyası; Türkiye varsayılan dökümdür, diğerleri indirilir."""
    if bolge in ("europe/turkey", "turkey"):
        return pbf_yolu()
    ad = bolge.rstrip("/").split("/")[-1]
    p = KOK / "veri" / f"{ad}-latest.osm.pbf"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        url = f"https://download.geofabrik.de/{bolge}-latest.osm.pbf"
        t0 = time.time()
        subprocess.run(["curl", "-fsSL", "--retry", "5", "--retry-delay", "10", "-o", str(p), url], check=True)
        log(f"OSM dökümü indirildi: {ad} {p.stat().st_size / 1e6:.0f} MB, {time.time() - t0:.0f} sn")
    return p


def cikar_onbellekli(tarif_id: str, siniflar, calisma_dizini: Path, log=print, bolgeler=None) -> tuple[list[dict], dict]:
    """Aynı PBF ve aynı kurallar için sonucu veri/onbellek altında saklar (yerel denemeleri hızlandırır).
    bolgeler verilirse (Geofabrik yolları) her dökümden ayrı çıkarılıp birleştirilir; her çokgene 'bolge' yazılır."""
    if bolgeler:
        hepsi, tarihler, boyut = [], [], 0
        for b in bolgeler:
            ad = b.rstrip("/").split("/")[-1]
            pbf = bolge_pbf(b, log)
            imza = _imza(siniflar, pbf)
            yol = KOK / "veri" / "onbellek" / f"osm_{tarif_id}_{ad}_{imza}.pkl"
            if yol.exists():
                parca = pickle.loads(yol.read_bytes())
            else:
                parca = cikar(pbf, siniflar, Path(calisma_dizini) / ad, log)
                yol.parent.mkdir(parents=True, exist_ok=True)
                yol.write_bytes(pickle.dumps(parca))
            for h in parca:
                h["bolge"] = ad
                h["id"] = f"{ad}:{h['id']}"
            log(f"OSM bölge {ad}: {len(parca)} çokgen")
            hepsi += parca
            boyut += pbf.stat().st_size
            tarihler.append(time.strftime("%Y-%m-%d", time.gmtime(pbf.stat().st_mtime)))
        return hepsi, {"pbf_boyut": boyut, "pbf_tarih": min(tarihler)}
    pbf = pbf_yolu()
    if not pbf.exists():
        raise FileNotFoundError(f"OSM dökümü yok: {pbf}")
    imza = _imza(siniflar, pbf)
    yol = KOK / "veri" / "onbellek" / f"osm_{tarif_id}_{imza}.pkl"
    bilgi = {"pbf_boyut": pbf.stat().st_size, "pbf_tarih": time.strftime("%Y-%m-%d", time.gmtime(pbf.stat().st_mtime))}
    if yol.exists():
        log(f"OSM önbellek: {yol.name}")
        return pickle.loads(yol.read_bytes()), bilgi
    sonuc = cikar(pbf, siniflar, calisma_dizini, log)
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_bytes(pickle.dumps(sonuc))
    return sonuc, bilgi
