"""Motor: Wikimedia Commons fotoğraflarından Türkçe etiketli sınıflandırma setleri (resmî MediaWiki API). 31.12.2026.

Sahip: "uydu ve doğa dışında apayrı konular". Bu motor yapı türü, araç, alet, yemek, mineral gibi doğa dışı konularda
Commons kategori ağacından fotoğraf toplar. Etiket = dosyanın bulunduğu kategori ağacı (topluluk kategorilemesi).

Kurallar:
- Yalnız dosya BAŞINA lisansı CC0, kamu malı, CC-BY (2.0-4.0) ya da CC-BY-SA (2.0-4.0) olanlar; NC/ND/GFDL-yalnız/bilinmeyen atılır.
  Set lisansı CC-BY-SA-4.0 olarak yazılır (BY ve CC0 öğeler uyumludur); BY-SA 2.0/2.5/3.0 öğelerinin kendi lisansı atıf
  listesinde dosya başına yazılıdır.
- Yalnız JPEG/PNG fotoğraf: harita, çizim, logo, SVG, tarama, plan vb. kategori ve ad süzgeciyle atılır.
  Yüzü ön planda olan görüntü (OpenCV Haar, kare alanının %2,5'i ve üstü) atılır; kişi/portre kategorileri atılır.
- Bölme yükleyen/yazar düzeyindedir (aynı kişinin bütün fotoğrafları aynı bölümde); bir yazarın sınıf başına tavanı vardır.
- Bir dosya bir sınıfta ve bir temada bulunur: iki sınıfa düşen dosya iki sınıftan da atılır; algısal özet (dHash)
  kopyaları tema genelinde elenir.
- API nezaketi: seri istek, maxlag=5, 429/503'te Retry-After'a uyulur, birkaç denemeden sonra vazgeçilir.
  Görüntüler yalnız Wikimedia'nın standart küçük resim genişliğinde (500 px) indirilir.
"""
from __future__ import annotations

import collections
import csv
import hashlib
import html
import json
import os
import random
import re
import shutil
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
import requests

try:                                   # Windows'ta sistem sertifika deposu (CI'da gerekmez)
    import truststore
    truststore.inject_into_ssl()
except Exception:                      # noqa: BLE001
    pass

API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "EvrenSetFabrikasi/0.1 (https://github.com/mveyseldelibas/evren-set-fabrikasi; open dataset builder) python-requests"}
THUMB_GENISLIK = 500        # Wikimedia standart küçük resim genişliği
EN_UZUN = 384               # kaydedilen görüntünün en uzun kenarı (eğitim 224 px)
DHASH_ESIK = 5
YAZAR_TAVANI = 10           # bir yazarın bir sınıftaki en çok fotoğrafı
KATEGORI_BASINA = 25        # bir kategoriden en çok bu kadar dosya adayı (tek kategori sınıfı ele geçirmesin)
YUZ_ESIGI = 0.025           # yüz alanı / kare alanı bu orandan büyükse atılır
API_ARALIK = 0.8            # saniye; API çağrıları seri
IZINLI_LISANSLAR_DOSYA = ("CC0-1.0", "Kamu malı", "CC-BY-2.0", "CC-BY-2.5", "CC-BY-3.0", "CC-BY-4.0",
                          "CC-BY-SA-2.0", "CC-BY-SA-2.5", "CC-BY-SA-3.0", "CC-BY-SA-4.0")

# Dosya adı ve dosyanın kategorilerinde fotoğraf olmayanı ve riskli olanı ayıklayan genel süzgeçler.
AD_YASAK = re.compile(
    r"\b(map|maps|plan|plans|diagram|logo|coat of arms|flag|scan|scans|drawing|sketch|schematic|poster|stamp|banknote|"
    r"screenshot|postcard|engraving|lithograph|painting|illustration|icon|chart|blueprint|floorplan|sign|signs|"
    r"panorama|collage|montage|infographic|cutaway|reconstruction|rendering|render|model|toy|replica|poster)\b", re.I)
KAT_YASAK = re.compile(
    r"\b(maps?|diagrams?|plans?|drawings?|paintings?|logos?|svg|scans?|scanned|engravings?|lithographs?|illustrations?|"
    r"postcards?|posters?|stamps?|banknotes?|screenshots?|manuscripts?|documents?|books?|texts?|signs?|signage|"
    r"people|persons?|portraits?|women|men|children|crowds?|selfies?|visitors?|tourists?|"
    r"deletion|copyright violations?|speedy|collages?|montages?|reconstructions?|renderings?|3d models?|"
    r"models? of|miniatures?|toys?|replicas?|cartoons?|caricatures?|comics?|"
    r"prints?|etchings?|gallica|biblioth\w*|librar\w*|archives?|plates?|historical (images|photographs|pictures)|black and white|monochrome|sepia|"
    r"museum objects?|exhibits?|displays?|exhibitions?|events?|demonstrations?|protests?|weddings?|ceremon\w+|celebrations?|"
    r"restaurant staff|chefs?|cooks?|waiters?|workers?|soldiers?|military|weapons?|guns?|firearms?|tanks?|warships?)\b", re.I)
YAZAR_BELIRSIZ = re.compile(r"^(unknown|anonymous|anonim|bilinmiyor|see below|\?+|none|n/?a|-+)$", re.I)


def log(*a):
    print("[commons_foto]", *a, flush=True)


class Vazgec(RuntimeError):
    """Wikimedia art arda sınırladı; ısrar edilmez."""


# ---------------------------------------------------------------- API istemcisi
class Istemci:
    """Seri MediaWiki API istemcisi. maxlag=5; 429/503 yanıtında Retry-After'a uyar, en çok 4 denemeden sonra vazgeçer.
    COMMONS_ONBELLEK=<dizin> verilirse yanıtlar diske yazılır (yalnız yerel ölçüm/pilot için)."""

    def __init__(self, aralik: float = API_ARALIK, onbellek: str | os.PathLike | None = None):
        self.s = requests.Session()
        self.s.headers.update(UA)
        self.aralik = aralik
        self.son = 0.0
        self.cagri = 0
        o = onbellek or os.environ.get("COMMONS_ONBELLEK")
        self.onbellek = Path(o) if o else None
        if self.onbellek:
            self.onbellek.mkdir(parents=True, exist_ok=True)

    def api(self, **p) -> dict:
        p = {**p, "format": "json", "formatversion": "2", "maxlag": 5}
        anahtar = None
        if self.onbellek:
            anahtar = self.onbellek / (hashlib.sha1(json.dumps(p, sort_keys=True).encode()).hexdigest() + ".json")
            if anahtar.exists():
                return json.loads(anahtar.read_text(encoding="utf-8"))
        for d in range(6):
            bekle = max(0.0, self.aralik - (time.time() - self.son))
            time.sleep(bekle)
            self.son = time.time()
            self.cagri += 1
            try:
                r = self.s.post(API, data=p, timeout=60) if "titles" in p else self.s.get(API, params=p, timeout=60)   # uzun başlık listesi: POST (414'ü önler)
            except requests.RequestException:
                time.sleep(min(60, 8 * (d + 1)))
                continue
            if r.status_code == 200:
                try:
                    j = r.json()
                except ValueError:
                    time.sleep(5); continue
                if (j.get("error") or {}).get("code") == "maxlag":
                    time.sleep(min(60, int(r.headers.get("Retry-After", "10")) + 1)); continue
                if "error" in j:
                    raise RuntimeError(f"Commons API hatası: {j['error'].get('code')}")
                if anahtar:
                    anahtar.write_text(json.dumps(j, ensure_ascii=False), encoding="utf-8")
                return j
            if r.status_code in (429, 503):
                w = int(r.headers.get("Retry-After", "30")) if str(r.headers.get("Retry-After", "30")).isdigit() else 30
                log(f"HTTP {r.status_code}, Retry-After {w} sn")
                if w > 180:
                    raise Vazgec(f"Commons Retry-After {w} sn; vazgeçildi")
                time.sleep(w + 2)
                continue
            time.sleep(5)
        raise Vazgec("Commons API yanıt vermedi ya da sınırladı; vazgeçildi")


# ---------------------------------------------------------------- kategori ağacı
def kategori_icerigi(ist: Istemci, kat: str) -> tuple[list[str], list[str]]:
    """(dosya başlıkları, alt kategori başlıkları). Büyük kategorilerde dosyalar alt kategorilerden önce gelmez, bu yüzden
    iki ayrı çağrı yapılır; her biri ilk 500 kayıtla sınırlıdır."""
    alt = [m["title"] for m in (ist.api(action="query", list="categorymembers", cmtitle=kat, cmtype="subcat", cmlimit=500,
                                         cmprop="title").get("query") or {}).get("categorymembers", [])]
    dosya = [m["title"] for m in (ist.api(action="query", list="categorymembers", cmtitle=kat, cmtype="file", cmlimit=500,
                                          cmprop="title").get("query") or {}).get("categorymembers", [])]
    return dosya, alt


def kategori_tara(ist: Istemci, kokler: list[str], derinlik: int, hedef: int, tohum: str, butce: int,
                  alt_yasak: re.Pattern | None = None, kategori_basina: int = KATEGORI_BASINA) -> tuple[dict, collections.Counter]:
    """Kategori ağacını genişlik öncelikli gezer; her seviyede sırayı tohumla karıştırır, kategori başına en çok
    `kategori_basina` dosya alır (çok sayıda bina/nesne kategorisinden çeşitlilik). Çağrı bütçesi ya da hedef dolunca durur.
    Dönüş: {dosya başlığı: gelen kategori}, sayaçlar."""
    rng = random.Random(tohum)
    gorulen, dosyalar, say = set(), {}, collections.Counter()
    seviye = list(dict.fromkeys(kokler))
    ilk = ist.cagri
    for d in range(derinlik + 1):
        rng.shuffle(seviye)
        sonraki = []
        for kat in seviye:
            if len(dosyalar) >= hedef or ist.cagri - ilk >= butce:
                say["butce_ya_da_hedef"] += 1
                break
            if kat in gorulen:
                continue
            gorulen.add(kat)
            f, a = kategori_icerigi(ist, kat)
            say["kategori"] += 1
            rng.shuffle(f)
            for t in f[:kategori_basina]:
                dosyalar.setdefault(t, kat)
            if d < derinlik:
                for x in a:
                    if not (alt_yasak and alt_yasak.search(x[9:])) and x not in gorulen:
                        sonraki.append(x)
                    else:
                        say["alt_kategori_atlandi"] += 1
        seviye = sonraki
        if len(dosyalar) >= hedef or ist.cagri - ilk >= butce:
            break
    say["aday_dosya"] = len(dosyalar)
    return dosyalar, say


# ---------------------------------------------------------------- dosya bilgisi ve süzgeçler
_ETIKET = re.compile(r"<[^>]+>")


def _metin(x: str | None, n: int = 140) -> str:
    t = html.unescape(_ETIKET.sub(" ", x or ""))
    return re.sub(r"\s+", " ", t).strip()[:n]


def lisans_coz(kisa: str | None) -> str | None:
    """LicenseShortName -> dosya lisansı kodu ya da None (izinli değil)."""
    k = re.sub(r"\s+", " ", (kisa or "").strip().lower())
    if not k:
        return None
    if k.startswith("cc0") or k in ("cc zero", "cc-zero"):
        return "CC0-1.0"
    if k in ("public domain", "pd", "pd-self") or k.startswith("public domain") or re.match(r"^pd[- ]", k):
        return "Kamu malı"
    m = re.match(r"^cc[ -]by(?:[ -](sa))?[ -](2\.0|2\.5|3\.0|4\.0)(?: ([a-z]{2}))?$", k)
    if m:
        return f"CC-BY{'-SA' if m.group(1) else ''}-{m.group(2)}"
    return None


def bilgi_al(ist: Istemci, basliklar: list[str]) -> list[dict]:
    """50'lik gruplarla imageinfo + extmetadata; yalnız ham bilgi (süzgeç `uygun` içinde)."""
    cikti = []
    yigin = [basliklar[i:i + 50] for i in range(0, len(basliklar), 50)][::-1]
    while yigin:
        grup = yigin.pop()
        try:
            j = ist.api(action="query", prop="imageinfo", titles="|".join(grup),
                        iiprop="url|mime|size|user|extmetadata", iiurlwidth=THUMB_GENISLIK,
                        iiextmetadatafilter="LicenseShortName|LicenseUrl|Artist|Credit|Categories|Restrictions|ObjectName")
        except RuntimeError as h:
            if "urlparamnormal" not in str(h):
                raise
            if len(grup) == 1:   # Commons'ın reddettiği tek bozuk başlık: yalnız o atlanır
                log(f"geçersiz başlık atlandı: {grup[0]!r}"); continue
            o = len(grup) // 2
            yigin += [grup[o:], grup[:o]]
            continue
        for p in (j.get("query") or {}).get("pages", []):
            ii = (p.get("imageinfo") or [None])[0]
            if not ii or p.get("missing"):
                continue
            em = ii.get("extmetadata") or {}
            g = lambda k: (em.get(k) or {}).get("value")   # noqa: E731
            cikti.append({"sayfa": p["pageid"], "baslik": p["title"], "mime": ii.get("mime"), "w": ii.get("width"), "h": ii.get("height"),
                          "thumb": ii.get("thumburl") or ii.get("url"), "kullanici": ii.get("user") or "",
                          "lisans_kisa": g("LicenseShortName"), "lisans_url": g("LicenseUrl") or "", "yazar": _metin(g("Artist")),
                          "kategoriler": [c for c in (g("Categories") or "").split("|") if c], "kisit": _metin(g("Restrictions")),
                          "ad": _metin(g("ObjectName"))})
    return cikti


def uygun(b: dict, tema_yasak: re.Pattern | None = None, say: collections.Counter | None = None) -> dict | None:
    """Süzgeç: lisans, fotoğraf mı, boyut, kategori/ad yasakları. Uygunsa lisans ve yazar alanları eklenmiş kayıt döner."""
    say = say if say is not None else collections.Counter()
    lis = lisans_coz(b.get("lisans_kisa"))
    if not lis:
        say["lisans_disi"] += 1; return None
    if b.get("kisit"):
        say["kisitli"] += 1; return None
    if b.get("mime") not in ("image/jpeg", "image/png"):
        say["jpeg_png_degil"] += 1; return None
    w, h = b.get("w") or 0, b.get("h") or 0
    if min(w, h) < 300 or max(w, h) < 480:
        say["kucuk"] += 1; return None
    if max(w, h) / max(1, min(w, h)) > 2.6:
        say["panorama_orani"] += 1; return None
    ad = b["baslik"][5:].rsplit(".", 1)[0].replace("_", " ")
    if AD_YASAK.search(ad) or (tema_yasak and tema_yasak.search(ad)):
        say["ad_yasak"] += 1; return None
    for c in b.get("kategoriler", []):
        if KAT_YASAK.search(c) or (tema_yasak and tema_yasak.search(c)):
            say["kategori_yasak"] += 1; return None
    yazar = b.get("yazar") or ""
    if not yazar or YAZAR_BELIRSIZ.match(yazar):
        yazar = b.get("kullanici") or ""
    if not yazar:
        say["yazar_yok"] += 1; return None
    anahtar = "y:" + re.sub(r"\W+", "", yazar.lower())[:60]
    return {**b, "lisans": lis, "yazar": yazar, "yazar_anahtari": anahtar}


# ---------------------------------------------------------------- sınıf adayları
def sinif_adaylari(ist: Istemci, sinif: dict, tema: dict, ust: int, tohum: str, pilot: bool) -> tuple[list[dict], collections.Counter]:
    """Bir sınıf için uygun adaylar (yazar tavanı uygulanmış, tohumla karıştırılmış)."""
    tema_yasak = re.compile(tema["yasak"], re.I) if tema.get("yasak") else None
    sinif_yasak = re.compile(sinif["yasak"], re.I) if sinif.get("yasak") else None
    alt_yasak = re.compile(sinif.get("alt_yasak") or tema.get("alt_yasak") or r"^$", re.I) if (sinif.get("alt_yasak") or tema.get("alt_yasak")) else None
    hedef = 60 if pilot else int(ust * 4.5)
    butce = 14 if pilot else tema.get("cagri_butcesi", 200)
    birlesik = re.compile("|".join(x.pattern for x in (tema_yasak, sinif_yasak) if x), re.I) if (tema_yasak or sinif_yasak) else None
    dosyalar, say = kategori_tara(ist, sinif["kategoriler"], sinif.get("derinlik", tema.get("derinlik", 3)), hedef, tohum, butce, alt_yasak)
    bilgiler = bilgi_al(ist, sorted(dosyalar))
    say["bilgi_alinan"] = len(bilgiler)
    anahtar = re.compile(sinif["anahtar"], re.I) if sinif.get("anahtar") else None
    ok, kisi = [], collections.Counter()
    rng = random.Random(tohum + ":sec")
    rng.shuffle(bilgiler)
    for b in bilgiler:
        u = uygun(b, birlesik, say)
        if not u:
            continue
        if anahtar and not any(anahtar.search(c) for c in u["kategoriler"]):      # dosyanın kendi kategorilerinden biri sınıfı adlandırmalı
            say["anahtar_yok"] += 1; continue
        if anahtar and sinif.get("baslik_sart") and not anahtar.search(u["baslik"][5:]):      # dosya adı da sınıfı anmalı (en sıkı mod)
            say["baslik_anahtar_yok"] += 1; continue
        if kisi[u["yazar_anahtari"]] >= YAZAR_TAVANI:
            say["yazar_tavani"] += 1; continue
        kisi[u["yazar_anahtari"]] += 1
        u["gelen_kategori"] = dosyalar.get(b["baslik"], "")
        ok.append(u)
    say["uygun"] = len(ok)
    say["yazar_sayisi"] = len(kisi)
    return ok, say


# ---------------------------------------------------------------- görüntü
def _dhash(g: np.ndarray) -> int:
    k = cv2.resize(cv2.cvtColor(g, cv2.COLOR_BGR2GRAY), (9, 8), interpolation=cv2.INTER_AREA)
    b = (k[:, 1:] > k[:, :-1]).flatten()
    return int("".join("1" if x else "0" for x in b), 2)


_yuz = threading.local()


def yuz_var_mi(g: np.ndarray) -> bool:
    """Ön plandaki yüz: kare alanının YUZ_ESIGI'ndan büyük yüz bulunursa True (Haar kademesi; kaba ama ucuz)."""
    if not hasattr(_yuz, "k"):
        _yuz.k = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        if _yuz.k.empty():          # OpenCV 5 tekerleği Haar dosyalarını taşımaz: sessizce süzgeçsiz geçilmez
            raise RuntimeError("Yüz süzgeci için OpenCV 4.x (opencv-python-headless<5) gerekir; Haar kademesi bulunamadı")
    gri = cv2.cvtColor(g, cv2.COLOR_BGR2GRAY)
    o = 320 / max(gri.shape)
    if o < 1:
        gri = cv2.resize(gri, None, fx=o, fy=o, interpolation=cv2.INTER_AREA)
    alan = gri.shape[0] * gri.shape[1]
    for (_x, _y, fw, fh) in _yuz.k.detectMultiScale(gri, 1.15, 6, minSize=(24, 24)):
        if fw * fh / alan >= YUZ_ESIGI:
            return True
    return False


def renk_durumu(g: np.ndarray) -> dict:
    """Eski/siyah-beyaz fotoğraf, gravür ve belge taramasını görüntüden ayıklamak için basit renk ölçüleri.
    gri: canlı renkli piksel oranı %6'dan az; sepya: renkli piksellerin %92'si 15 birimlik tek bir ton aralığında ve doygunluk düşük;
    beyaz: pikselin %60'ından fazlası beyaza yakın (belge, çizim, harita)."""
    hsv = cv2.cvtColor(g, cv2.COLOR_BGR2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    canli = (s > 35) & (v > 40)
    oran = float(canli.mean())
    gri = oran < 0.06
    sepya = False
    if not gri:
        hist = np.bincount(h[canli].ravel(), minlength=180).astype(float)
        pencere = max(float(np.convolve(np.concatenate([hist, hist[:14]]), np.ones(15), "valid").max()), 1.0)
        sepya = pencere / hist.sum() > 0.92 and float(s[canli].mean()) < 110
    beyaz = float(((v > 235) & (s < 25)).mean()) > 0.60
    return {"gri": gri, "sepya": sepya, "beyaz": beyaz}


class _Indirici:
    """Thumb indirme: en çok 2 eşzamanlı, her istekten sonra kısa bekleme, 429'da Retry-After'a bir kez uyar, ısrar etmez."""

    def __init__(self):
        self.yerel = threading.local()
        self.kilit = threading.Lock()
        self.art_arda_429 = 0

    def __call__(self, a: dict) -> np.ndarray | None:
        if self.art_arda_429 >= 4:
            raise Vazgec("upload.wikimedia.org art arda 429 verdi; vazgeçildi")
        if not hasattr(self.yerel, "s"):
            self.yerel.s = requests.Session(); self.yerel.s.headers.update(UA)
        for d in range(2):
            try:
                r = self.yerel.s.get(a["thumb"], timeout=60)
            except requests.RequestException:
                time.sleep(2); continue
            time.sleep(0.25)
            if r.status_code == 200 and r.content:
                with self.kilit:
                    self.art_arda_429 = 0
                try:
                    g = cv2.imdecode(np.frombuffer(r.content, np.uint8), cv2.IMREAD_COLOR)
                except cv2.error:            # bellek ya da bozuk dosya: bu dosya atlanır
                    return None
                return g if g is not None and min(g.shape[:2]) >= 200 else None
            if r.status_code in (429, 503):
                with self.kilit:
                    self.art_arda_429 += 1
                w = r.headers.get("Retry-After", "20")
                time.sleep(min(60, int(w) if str(w).isdigit() else 20))
                continue
            return None
        return None


def _kaydet(g: np.ndarray, yol: Path) -> None:
    h, w = g.shape[:2]
    o = EN_UZUN / max(h, w)
    if o < 1:
        g = cv2.resize(g, (round(w * o), round(h * o)), interpolation=cv2.INTER_AREA)
    yol.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(yol), g, [cv2.IMWRITE_JPEG_QUALITY, 90])


def _bolum(kisi: str, tohum: str) -> str:
    v = int(hashlib.sha1((tohum + kisi).encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    return "train" if v < 0.70 else "val" if v < 0.90 else "test"


def _n(x) -> str:
    return f"{int(x):,}".replace(",", ".")


def _denetci(tid: str, siniflar: list[dict]):
    from tarifler.commons_denetim import Denetci
    return Denetci(tid, siniflar)


# ---------------------------------------------------------------- hazırlık
def hazirla(tarif: dict, calisma: Path, pilot: int | None = None) -> dict:
    calisma = Path(calisma)
    siniflar = tarif["sinif_tanimlari"][: pilot] if pilot else tarif["sinif_tanimlari"]
    ust = 15 if pilot else tarif["sinif_basina"]
    denetci = None if pilot else _denetci(tarif["id"], siniflar)      # yerel küçük pilotta model indirilmez; başta yüklenir ki hata erken görünsün
    ist = Istemci()
    sayac, dusen = collections.Counter(), []
    aday = {}
    for s in siniflar:
        a, sy = sinif_adaylari(ist, s, tarif, ust, f"{tarif['id']}:{s['ad']}", bool(pilot))
        sayac.update({k: v for k, v in sy.items() if k not in ("uygun", "yazar_sayisi")})
        log(f"{s['ad']}: {len(a)} uygun aday, {sy['yazar_sayisi']} yazar ({dict(sy)})")
        if not pilot and len(a) < tarif["en_az_sinif"]:
            dusen.append((s["ad"], f"yalnız {len(a)} uygun fotoğraf")); continue
        aday[s["ad"]] = a
    # iki sınıfa düşen dosya iki sınıftan da atılır
    sahip = collections.defaultdict(list)
    for ad, a in aday.items():
        for x in a:
            sahip[x["sayfa"]].append(ad)
    cakisan = {p for p, v in sahip.items() if len(v) > 1}
    sayac["sinif_cakismasi"] = len(cakisan)
    indir = _Indirici()
    elenen = calisma.parent / (calisma.name + "_elenen") if os.environ.get("COMMONS_DENEME") else None
    satirlar, bol_img, sinif_bolum = [], collections.Counter(), collections.defaultdict(collections.Counter)
    hashler, lis_say, yazarlar = [], collections.Counter(), collections.defaultdict(set)
    for ad, a in aday.items():
        a = [x for x in a if x["sayfa"] not in cakisan]
        tutulan = 0
        for i in range(0, len(a), 40):
            if tutulan >= ust:
                break
            parca = a[i:i + 40]
            with ThreadPoolExecutor(2) as ex:
                goruntuler = list(ex.map(indir, parca))
            var = [k for k, g in enumerate(goruntuler) if g is not None]
            puan = dict(zip(var, denetci.olasilik([goruntuler[k] for k in var]))) if denetci and var else {}
            for k, p in puan.items():
                if not denetci.gecer(p, ad):
                    if elenen and sayac["konu_disi:" + ad] < 12:
                        _kaydet(goruntuler[k], elenen / ad / f"{parca[k]['sayfa']}.jpg")
                    sayac["konu_disi"] += 1; sayac["konu_disi:" + ad] += 1
                    parca[k] = None
            for x, g in zip(parca, goruntuler):
                if tutulan >= ust:
                    break
                if x is None:            # görüntü denetiminde konu dışı bulundu
                    continue
                if g is None:
                    sayac["indirilemedi"] += 1; continue
                if yuz_var_mi(g):
                    sayac["yuz_on_planda"] += 1; continue
                rd = renk_durumu(g)
                if rd["gri"]:
                    sayac["siyah_beyaz"] += 1; continue
                if rd["sepya"] and tarif.get("ele_sepya"):
                    sayac["sepya_tonlu"] += 1; continue
                if rd["beyaz"] and tarif.get("ele_beyaz_sayfa"):
                    sayac["beyaz_sayfa"] += 1; continue
                h = _dhash(g)
                if any(bin(h ^ y).count("1") <= DHASH_ESIK for y in hashler):
                    sayac["kopya"] += 1; continue
                hashler.append(h)
                b = _bolum(x["yazar_anahtari"], tarif["id"])
                dosya = f"commons_{x['sayfa']}.jpg"
                _kaydet(g, calisma / "images" / b / ad / dosya)
                tutulan += 1
                bol_img[b] += 1; sinif_bolum[b][ad] += 1; lis_say[x["lisans"]] += 1
                yazarlar[ad].add(x["yazar_anahtari"])
                satirlar.append([f"{b}/{ad}/{dosya}", b, ad, x["baslik"], f"https://commons.wikimedia.org/?curid={x['sayfa']}",
                                 x["yazar"], x["lisans"], x["lisans_url"], f"{x['yazar']}, {x['lisans']}, via Wikimedia Commons"])
        if not pilot and tutulan < max(30, tarif["en_az_sinif"] // 2):
            for b in ("train", "val", "test"):                       # kendi ürettiğimiz sınıf klasörü: yarım sınıf bırakılmaz
                shutil.rmtree(calisma / "images" / b / ad, ignore_errors=True)
            satirlar = [r for r in satirlar if r[2] != ad]
            for b in ("train", "val", "test"):
                bol_img[b] -= sinif_bolum[b].pop(ad, 0)
            dusen.append((ad, f"indirme/kopya/yüz süzgecinden sonra yalnız {tutulan}"))
            continue
        log(f"{ad}: {tutulan} görüntü yazıldı")
    sinif_adlari = sorted({r[2] for r in satirlar})
    eksik = [c for c in sinif_adlari if not sinif_bolum["val"].get(c)]
    with open(calisma / "atif.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dosya", "bolum", "sinif", "commons_dosya", "sayfa_url", "yazar", "lisans", "lisans_url", "atif"])
        w.writerows(satirlar)
    bol = {b: v for b, v in bol_img.items() if v}
    ozet = {
        "tarif": tarif["id"], "siniflar": sinif_adlari,
        "dusen_siniflar": [d[0] for d in dusen], "dusen_nedenleri": dusen,
        "goruntu_bolum": bol, "goruntu_toplam": sum(bol.values()),
        "pencere_bolum": bol, "pencere_toplam": sum(bol.values()),
        "etiket_satiri_bolum_sinif": {b: dict(c) for b, c in sinif_bolum.items()},
        "goruntu_sayisi_sinifi_iceren": {b: dict(c) for b, c in sinif_bolum.items()},
        "valde_ornegi_olmayan": eksik, "lisans_dagilimi": dict(lis_say),
        "yazar_sayisi": {k: len(v) for k, v in yazarlar.items()},
        "kaynak_satiri": "Kaynak: Wikimedia Commons fotoğrafları (kategori ağacı, resmî MediaWiki API)",
        "atlanan_ve_sayaclar": dict(sayac), "api_cagrisi": ist.cagri, "uretim_zamani": time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime()),
    }
    (calisma / "ozet.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=1), encoding="utf-8")
    if not pilot and not os.environ.get("COMMONS_DENEME"):
        from tarifler import gbif_foto
        gbif_foto._atif_yayimla(tarif, calisma)
    log(f"bitti: {ozet['goruntu_toplam']} görüntü, {len(sinif_adlari)} sınıf, bölüm {bol}, düşen {len(dusen)}, API {ist.cagri} çağrı")
    return ozet


# ---------------------------------------------------------------- kart metinleri
def yontem_metni(tarif: dict, ozet: dict) -> str:
    return f"""1. Sınıf listesi: {tarif['amac']} Her sınıf bir ya da birkaç Wikimedia Commons kategorisinin alt ağacına karşılık gelir (en çok 3-4 seviye).
2. Dosyalar: resmî MediaWiki API ile (seri istek, maxlag=5) kategori ağacı genişlik öncelikli gezildi; bir kategoriden en çok {KATEGORI_BASINA} dosya alındı ki tek bir yapı ya da nesne sınıfı ele geçirmesin. Etiket, dosyanın bulunduğu kategori ağacıdır (topluluk kategorilemesi; elle denetlenmedi). Ardından açık bir görüntü-metin modeli (LAION CLIP ViT-L/14) her fotoğrafı sınıf tarifleriyle karşılaştırdı; konusu temaya ya da sınıfına uymayan {_n(ozet.get('atlanan_ve_sayaclar', {}).get('konu_disi', 0))} fotoğraf atıldı. Model etiketi değiştirmez, yalnız eler; bu eleme seti modelin kolay tanıdığı karelere doğru bir miktar kaydırabilir.
3. Süzgeçler: yalnız dosya lisansı CC0, kamu malı, CC-BY (2.0-4.0) ya da CC-BY-SA (2.0-4.0) olanlar; NC, ND, yalnız GFDL ve bilinmeyen lisanslar atıldı. JPEG/PNG olmayan, kısa kenarı 300 px'den küçük, çok geniş oranlı dosyalar; adı ya da kategorisi harita, plan, çizim, logo, tarama, iç mekân, kişi/portre vb. içerenler atıldı. Kare alanının %2,5'inden büyük yüz bulunan görüntüler ile siyah-beyaz (gri tonlu) görüntüler atıldı (kaba görüntü süzgeçleri); bazı temalarda sepya tonlu ve beyaz zeminli sayfa/çizim görüntüleri de atıldı. Bir sınıfın kategorilerinden biri sınıf adını taşımayan dosyalar (yanlış dala düşenler) bazı sınıflarda atıldı.
4. Görüntü: Wikimedia'nın standart {THUMB_GENISLIK} px küçük resmi indirildi, en uzun kenar {EN_UZUN} px'e küçültüldü (değiştirilmiş eser). Tema genelinde algısal özet (dHash) farkı {DHASH_ESIK} bit ya da daha az olan kopyalar atıldı; iki sınıfa düşen dosya iki sınıftan da atıldı.
5. Denge: sınıf başına en çok {_n(tarif['sinif_basina'])} fotoğraf; bir yazarın sınıf başına en çok {YAZAR_TAVANI} fotoğrafı; {tarif['en_az_sinif']}'den az uygun fotoğrafı olan sınıf setten çıkarıldı{(': ' + ', '.join(ozet.get('dusen_siniflar') or [])) if ozet.get('dusen_siniflar') else ''}.
6. Bölme: yazar (yükleyen) düzeyinde (bir kişinin bütün fotoğrafları aynı bölümde), yaklaşık 70/20/10, sabit tohum."""


def set_readme(tarif: dict, ozet: dict, yontem: str) -> str:
    tr = {s["ad"]: s for s in tarif["sinif_tanimlari"]}
    e = ozet["etiket_satiri_bolum_sinif"]
    tablo = "".join(
        f"| `{s}` | {tr.get(s, {}).get('tr', '')} | " + " | ".join(_n(e.get(b, {}).get(s, 0)) for b in ("train", "val", "test")) + " |\n"
        for s in ozet["siniflar"])
    sinirlar = "".join(f"- {x}\n" for x in tarif["sinirlar"])
    g = ozet["goruntu_bolum"]
    lis = ", ".join(f"{k} {_n(v)}" for k, v in ozet.get("lisans_dagilimi", {}).items())
    return f"""# {tarif['ad']}

{tarif['aciklama']}

## Neden

{tarif['neden']}

## İçerik

- **{_n(ozet['goruntu_toplam'])} gerçek fotoğraf**, {len(ozet['siniflar'])} sınıf. Etiket türü: **görüntü sınıflandırma** (fotoğraf başına tek sınıf). Biçim: RGB JPEG, en uzun kenar {EN_UZUN} px, klasör = sınıf adı (ASCII).
- Bölümler: eğitim {_n(g.get('train', 0))}, doğrulama {_n(g.get('val', 0))}, test {_n(g.get('test', 0))}. Bölme yazar düzeyindedir.
- Dosya lisansları: {lis}.

| Sınıf | Türkçe ad | Eğitim | Doğrulama | Test |
|---|---|--:|--:|--:|
{tablo}
## Yöntem

{yontem}

## Sınırlar

{sinirlar}- Etiketler Wikimedia Commons kategorileridir (topluluk kategorilemesi); elle denetlenmedi, yanlış kategorilenmiş ya da birden çok konu içeren fotoğraflar olabilir.
- Fotoğraflar gönüllü fotoğrafçıların çektiği karelerdir: iyi ışıkta, tanınır açıdan çekilmiş örnekler çoktur; bu yüzden sahadaki gündelik fotoğrafta başarı düşebilir.
- Kaynak yüzeyi sınırlıdır: bazı sınıflar birkaç yüz kare ve sınırlı sayıda yazardan gelir.
- Tanıma yardımcısı bir veri setidir; envanter, koruma ya da değerleme kararı için tek başına kullanılmamalıdır.

## Lisans ve atıf

- Veri seti lisansı: **CC-BY-SA-4.0**. Dosyaların her birinin kendi lisansı vardır: CC0, kamu malı, CC-BY (2.0-4.0) ya da CC-BY-SA (2.0-4.0). BY-SA 2.0, 2.5 ve 3.0 lisanslı dosyalar için dosya başına lisans `atif.csv` içinde açıkça yazılıdır; bu dosyaları yeniden kullanırken kendi lisans koşullarına da uyun.
- **Fotoğraf atfı zorunludur.** Her dosya `commons_<sayfaNo>.jpg` adını taşır; `https://commons.wikimedia.org/?curid=<sayfaNo>` sayfası dosyayı, yazarı ve lisansı gösterir. Tam atıf listesi (dosya, Commons sayfası, yazar, dosya lisansı ve lisans adresi) set fabrikası deposunun `atif` sürümünde `{tarif['id']}-atif.csv.gz` dosyasındadır.
- Görüntüler yeniden boyutlandırılmıştır (değiştirilmiş eser).
- Kaynak: Wikimedia Commons (https://commons.wikimedia.org), resmî MediaWiki API ile listelendi.
- Kişisel veri: atıf listesindeki yazar adları lisans gereği yazılıdır; sette koordinat ya da başka kişisel veri yoktur. Yüzü ön planda olan görüntüler elenmeye çalışıldı (kaba süzgeç).
- Üretim kodu (MIT): set fabrikası deposu, tarif kodu `{tarif['id']}`, motor `tarifler/commons_foto.py`.
"""


def tarif_olustur(id, ad, aciklama, neden, amac, siniflar, model_adi, sinirlar, sinif_basina=200, en_az_sinif=80,
                  imgsz=224, epok=40, yasak=None, alt_yasak=None, derinlik=3, cagri_butcesi=200, ele_sepya=False, ele_beyaz_sayfa=False) -> dict:
    """siniflar: [{"ad": "cami", "tr": "Cami", "kategoriler": ["Category:Mosques in Turkey"], "derinlik": 3, "yasak": regex}]."""
    return {
        "id": id, "ad": ad, "aciklama": aciklama, "neden": neden, "amac": amac, "gorev": "classify",
        "sinif_tanimlari": siniflar, "siniflar": [{"ad": s["ad"], "tanim": s.get("tr", "")} for s in siniflar],
        "kaynaklar": [
            {"ad": "Wikimedia Commons (kategori ağacı, MediaWiki API)", "url": "https://commons.wikimedia.org",
             "lisans": "dosya başına CC0 / kamu malı / CC-BY 2.0-4.0 / CC-BY-SA 2.0-4.0"},
        ],
        "lisans": "CC-BY-SA-4.0",
        "lisans_gorunen": "CC-BY-SA-4.0 (dosya başına kendi lisansı ve atıf zorunlu; BY-SA 2.0/2.5/3.0 dosyaların lisansı atıf listesinde yazılıdır)",
        "mimari": "yolo11s-cls", "imgsz": imgsz, "epok": epok, "model_adi": model_adi, "sinirlar": sinirlar,
        "sinif_basina": sinif_basina, "en_az_sinif": en_az_sinif, "yasak": yasak, "alt_yasak": alt_yasak, "derinlik": derinlik,
        "cagri_butcesi": cagri_butcesi, "ele_sepya": ele_sepya, "ele_beyaz_sayfa": ele_beyaz_sayfa,
        "yontem": yontem_metni, "readme": set_readme,
        "bolge_metni": "dünya geneli (Wikimedia Commons)",
        "goruntu_metni": "Wikimedia Commons gönüllü fotoğrafı",
        "goruntu_atfi": "Wikimedia Commons fotoğrafçıları (dosya başına CC0 / kamu malı / CC-BY / CC-BY-SA; atıf listesi set kartında).",
        "goruntu_atfi_en": "Photos: Wikimedia Commons contributors (per-file CC0 / public domain / CC-BY / CC-BY-SA; attribution list linked in the dataset card).",
        "etiket_atfi": "Wikimedia Commons kategorileri (topluluk kategorilemesi)",
        "etiket_atfi_en": "Labels: Wikimedia Commons categories (community categorisation).",
        "etiket_notu": "Etiketler Wikimedia Commons kategorileridir; elle denetlenmedi, yakın sınıflarda ve çok konulu karelerde hata olabilir.",
        "cls_birim": "fotoğraf", "model_etiketleri": ["wikimedia-commons", "fotograf-siniflandirma"],
    }
