"""Motor: tür fotoğrafı sınıflandırma setleri (iNaturalist araştırma düzeyi gözlemleri, GBIF API ile listelenir). 19.12.2026.

Sahip 07.12: "uzaktan algılama yeterli, apayrı konular bul". Bu motor uydu/hava görüntüsü değil, doğa fotoğrafıdır:
tarım ve orman zararlıları, istilacı türler, zehirli bitkiler, yılanlar gibi Türkiye'de pratik karşılığı olan tür
tanıma setleri kurar.

Kurallar (biyocesitlilik-veri setiyle aynı):
- Yalnız FOTOĞRAF lisansı CC-BY-4.0 ya da CC0-1.0 olanlar (gözlem lisansı değil, fotoğrafınki). NC, ND, SA alınmaz.
- Evcil/yetiştirilen kayıtlar alınmaz. Sette koordinat yoktur; konumu gizlenmiş kayıtlar (informationWithheld) alınır ama
  ülkeleri de yazılmaz (19.12 pilotu: bu kayıtlar ham kaydın üçte biri, dışlamak Türkiye engereklerini düşürüyordu).
  Tehdit altındaki türler (IUCN CR/EN/VU; ör. deniz kaplumbağaları) de alınır: koruma izlemesi için gerekli, konum zaten yok.
- Gözlem başına tek fotoğraf; aynı gözlemcinin bir türde en çok GOZLEMCI_TAVANI gözlemi.
- 475 türlük "Türkiye Biyoçeşitlilik Fotoğrafları" setindeki gözlemler (tarifler/ek/biyo475_gozlem.txt.gz) alınmaz:
  setler birbirinin kopyası ya da parçası olmaz.
- Bölme gözlemci düzeyinde: bir gözlemcinin bütün fotoğrafları aynı bölümde (aynı kişi/aynı kamera sızıntısı yok).
- Etiketler iNaturalist topluluk kimliklendirmesidir (araştırma düzeyi = en az iki kişi, 2/3 uzlaşı); uzman denetimi yok.

Büyük indirme yalnız GitHub Actions'ta yapılır (fabrika koşusu). Görüntüler iNaturalist Open Data (AWS) kovasından gelir.
"""
from __future__ import annotations

import collections
import csv
import gzip
import hashlib
import json
import os
import random
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
import requests

INAT = "50c9509d-22c7-4a22-a47d-8c48425ef4a7"          # GBIF: iNaturalist Research-grade Observations
GBIF = "https://api.gbif.org/v1"
UA = {"User-Agent": "evren-set-fabrikasi (open dataset builder; github.com/mveyseldelibas/evren-set-fabrikasi)"}
LIS = {"http://creativecommons.org/licenses/by/4.0/": "CC-BY-4.0", "https://creativecommons.org/licenses/by/4.0/": "CC-BY-4.0",
       "http://creativecommons.org/publicdomain/zero/1.0/": "CC0-1.0", "https://creativecommons.org/publicdomain/zero/1.0/": "CC0-1.0"}
GOZLEMCI_TAVANI = 12        # bir gözlemcinin bir türdeki en çok gözlemi (tek kişinin fotoğrafları sınıfı ele geçirmesin)
EN_UZUN = 384               # kaydedilen görüntünün en uzun kenarı (eğitim 224 px)
DHASH_ESIK = 5              # tür içinde bu kadar bit ya da daha az farklı görüntüler kopya sayılır
ES = Path(__file__).parent / "ek" / "biyo475_gozlem.txt.gz"


def log(*a):
    print("[gbif_foto]", *a, flush=True)


def _get(s: requests.Session, yol: str, p: dict, deneme: int = 6) -> dict:
    for d in range(deneme):
        try:
            r = s.get(f"{GBIF}/{yol}", params=p, timeout=90)
            if r.status_code == 200:
                return r.json()
            if r.status_code in (400, 404):
                return {}
        except requests.RequestException:
            pass
        time.sleep(4 * (d + 1))
    raise RuntimeError(f"GBIF {yol} yanıt vermedi")


def tur_anahtari(s, ad: str) -> tuple[int | None, str | None]:
    m = _get(s, "species/match", {"name": ad, "strict": "true"})
    if not m.get("usageKey") or m.get("matchType") not in ("EXACT", "FUZZY") or m.get("rank") not in ("SPECIES", "GENUS", "FAMILY"):
        return None, None
    return m.get("acceptedUsageKey") or m["usageKey"], m.get("rank")


def _taban(k: int) -> dict:
    return {"datasetKey": INAT, "mediaType": "StillImage", "license": ["CC_BY_4_0", "CC0_1_0"], "taxonKey": k}


def adaylar(s, anahtar: int, istenen: int, haric: set[str]) -> tuple[list[dict], collections.Counter]:
    """Bir takson için uygun gözlemleri toplar. Sayfalar kayıt aralığına eşit yayılır (yalnız ilk sayfalar değil)."""
    say = collections.Counter()
    toplam = _get(s, "occurrence/search", {**_taban(anahtar), "limit": 0}).get("count") or 0
    if not toplam:
        return [], say
    sayfa = 300
    hedef_kayit = min(toplam, istenen * 3)               # süzgeçlerden sonra yetsin diye 3 kat aday
    n_sayfa = max(1, -(-hedef_kayit // sayfa))
    son = max(0, min(toplam, 99_700) - sayfa)
    ofsetler = sorted({int(round(i * son / max(1, n_sayfa - 1))) for i in range(n_sayfa)}) if n_sayfa > 1 else [0]
    gorulen, cikti, kisi = set(), [], collections.Counter()
    for off in ofsetler:
        j = _get(s, "occurrence/search", {**_taban(anahtar), "limit": sayfa, "offset": off})
        for o in j.get("results", []):
            say["ham"] += 1
            gid = str(o.get("occurrenceID") or "").rsplit("/", 1)[-1]
            if not gid or gid in gorulen:
                continue
            gorulen.add(gid)
            if gid in haric:
                say["baska_sette"] += 1; continue
            gizli = bool(o.get("informationWithheld"))     # konumu gizli: alınır ama ülkesi bile yazılmaz (sette konum yok)
            say["konum_gizli_alindi"] += gizli
            say["iucn_tehdit_alindi"] += o.get("iucnRedListCategory") in ("CR", "EN", "VU")
            if o.get("http://unknown.org/captive_cultivated") not in (None, "wild"):
                say["evcil"] += 1; continue
            foto = None
            for m in o.get("media") or []:
                l = LIS.get((m.get("license") or "").strip())
                if l and m.get("identifier") and "inaturalist-open-data" in m["identifier"]:
                    foto = {"foto_id": str(m.get("references") or "").rsplit("/", 1)[-1], "url": m["identifier"], "lisans": l,
                            "atif": m.get("creator") or m.get("rightsHolder") or "anonim"}
                    break
            if not foto or not foto["foto_id"]:
                say["lisansli_foto_yok"] += 1; continue
            kim = str(o.get("recordedBy") or o.get("rightsHolder") or foto["atif"])
            if kisi[kim] >= GOZLEMCI_TAVANI:
                say["gozlemci_tavani"] += 1; continue
            kisi[kim] += 1
            cikti.append({"gozlem": gid, "kisi": hashlib.sha1(kim.encode()).hexdigest()[:12], "ulke": None if gizli else o.get("countryCode"),
                          "yil": o.get("year"), **foto})
        time.sleep(0.3)
    say["uygun"] = len(cikti)
    return cikti, say


def _dhash(g: np.ndarray) -> int:
    k = cv2.resize(cv2.cvtColor(g, cv2.COLOR_BGR2GRAY), (9, 8), interpolation=cv2.INTER_AREA)
    b = (k[:, 1:] > k[:, :-1]).flatten()
    return int("".join("1" if x else "0" for x in b), 2)


def _indir(sess_yerel, a: dict) -> np.ndarray | None:
    if not hasattr(sess_yerel, "s"):
        sess_yerel.s = requests.Session(); sess_yerel.s.headers.update(UA)
    taban, uzanti = a["url"].rsplit("/", 1)[0], a["url"].rsplit(".", 1)[-1]
    for boy in ("medium", "small"):
        try:
            r = sess_yerel.s.get(f"{taban}/{boy}.{uzanti}", timeout=60)
        except requests.RequestException:
            time.sleep(2); continue
        if r.status_code == 200 and r.content:
            g = cv2.imdecode(np.frombuffer(r.content, np.uint8), cv2.IMREAD_COLOR)
            if g is not None and min(g.shape[:2]) >= 160:
                return g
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


def hazirla(tarif: dict, calisma: Path, pilot: int | None = None) -> dict:
    calisma = Path(calisma)
    haric = set(gzip.open(ES, "rt").read().split()) if ES.exists() else set()
    turler = tarif["turler"][: pilot] if pilot else tarif["turler"]
    ust = 15 if pilot else tarif["tur_basina"]
    s = requests.Session(); s.headers.update(UA)
    sayac, secilen, dusen = collections.Counter(), {}, []
    for t in turler:
        k, rank = tur_anahtari(s, t["bilimsel"])
        if not k:
            dusen.append((t["bilimsel"], "GBIF'te eşleşmedi")); continue
        a, sy = adaylar(s, k, ust, haric)
        sayac.update(sy)
        if not pilot and len(a) < tarif["en_az_tur"]:
            dusen.append((t["bilimsel"], f"yalnız {len(a)} uygun gözlem")); continue
        random.Random(f"{tarif['id']}:{t['bilimsel']}").shuffle(a)
        secilen[t["bilimsel"]] = {"tur": t, "aday": a}
        log(f"{t['bilimsel']}: {len(a)} uygun gözlem ({dict(sy)})")
    yerel = threading.local()
    satirlar, bol_img, sinif_bolum = [], collections.Counter(), collections.defaultdict(collections.Counter)
    ulke, yil = collections.Counter(), collections.Counter()
    for ad, v in secilen.items():
        klasor = ad.replace(" ", "_")
        hashler, tutulan = [], 0
        aday = v["aday"]
        for i in range(0, len(aday), 48):
            if tutulan >= ust:
                break
            parca = aday[i:i + 48]
            with ThreadPoolExecutor(8) as ex:
                goruntuler = list(ex.map(lambda a: _indir(yerel, a), parca))
            for a, g in zip(parca, goruntuler):
                if tutulan >= ust:
                    break
                if g is None:
                    sayac["indirilemedi"] += 1; continue
                h = _dhash(g)
                if any(bin(h ^ x).count("1") <= DHASH_ESIK for x in hashler):
                    sayac["kopya"] += 1; continue
                hashler.append(h)
                b = _bolum(a["kisi"], tarif["id"])
                _kaydet(g, calisma / "images" / b / klasor / f"inat_{a['foto_id']}.jpg")
                tutulan += 1
                bol_img[b] += 1; sinif_bolum[b][klasor] += 1
                ulke[a.get("ulke") or "?"] += 1
                if a.get("yil"):
                    yil[str(a["yil"])[:3] + "0'lar"] += 1
                satirlar.append([f"{b}/{klasor}/inat_{a['foto_id']}.jpg", b, ad, v["tur"].get("tr", ""),
                                 f"https://www.inaturalist.org/observations/{a['gozlem']}",
                                 f"https://www.inaturalist.org/photos/{a['foto_id']}", a["lisans"],
                                 f"(c) {a['atif']}, {a['lisans']}, via iNaturalist"])
        log(f"{ad}: {tutulan} görüntü yazıldı")
    # val ya da testte hiç örneği olmayan sınıf: bölüm dengesini bozmadan yalnız sayılır (öğe kaybı yok)
    siniflar = sorted({r[0].split("/")[1] for r in satirlar})
    eksik = [c for c in siniflar if not sinif_bolum["val"].get(c)]
    with open(calisma / "atif.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dosya", "bolum", "tur", "tr_ad", "gozlem_url", "foto_url", "lisans", "atif"])
        w.writerows(satirlar)
    lis = collections.Counter(r[6] for r in satirlar)
    ozet = {
        "tarif": tarif["id"], "siniflar": siniflar,
        "dusen_siniflar": [d[0] for d in dusen], "dusen_nedenleri": dusen,
        "goruntu_bolum": dict(bol_img), "goruntu_toplam": sum(bol_img.values()),
        "pencere_bolum": dict(bol_img), "pencere_toplam": sum(bol_img.values()),
        "etiket_satiri_bolum_sinif": {b: dict(c) for b, c in sinif_bolum.items()},
        "goruntu_sayisi_sinifi_iceren": {b: dict(c) for b, c in sinif_bolum.items()},
        "valde_ornegi_olmayan": eksik, "lisans_dagilimi": dict(lis),
        "ulke_ilk10": dict(ulke.most_common(10)), "tr_payi": round(ulke.get("TR", 0) / max(1, sum(ulke.values())), 3),
        "on_yil_dagilimi": dict(sorted(yil.items())), "kaynak_satiri": "Kaynak: iNaturalist araştırma düzeyi gözlemleri (GBIF API ile listelendi)",
        "atlanan_ve_sayaclar": dict(sayac), "uretim_zamani": time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime()),
    }
    (calisma / "ozet.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=1), encoding="utf-8")
    if not pilot:                      # pilot (kuru koşu) ağa hiçbir şey yazmaz
        _atif_yayimla(tarif, calisma)
    log(f"bitti: {ozet['goruntu_toplam']} görüntü, {len(siniflar)} sınıf, bölüm {dict(bol_img)}, düşen {len(dusen)}")
    return ozet


def _atif_yayimla(tarif: dict, calisma: Path) -> None:
    """Atıf listesini fabrika deposunun herkese açık `atif` sürümüne koyar (CI içinde; başarısızlık seti durdurmaz)."""
    if os.environ.get("CI") != "true" or os.environ.get("ATIF_YAYIMLA", "1") != "1":
        return
    import subprocess
    hedef = calisma.parent / f"{tarif['id']}-atif.csv.gz"
    try:
        with open(calisma / "atif.csv", "rb") as f, gzip.open(hedef, "wb") as g:
            g.write(f.read())
        subprocess.run(["gh", "release", "upload", "atif", str(hedef), "--clobber"], check=True, timeout=300)
        log("atıf listesi `atif` sürümüne kondu")
    except Exception as e:      # noqa: BLE001
        log(f"atıf listesi yüklenemedi ({type(e).__name__}); dosya adları yine fotoğraf sayfasına bağlanır")
    finally:
        hedef.unlink(missing_ok=True)


# ---------------------------------------------------------------- kart metinleri
def _n(x) -> str:
    return f"{int(x):,}".replace(",", ".")


def yontem_metni(tarif: dict, ozet: dict) -> str:
    return f"""1. Tür listesi: {tarif['amac']} Tür adları GBIF omurga taksonomisiyle eşleştirildi (kabul edilen ad).
2. Gözlemler: GBIF oluşum API'sinden yalnız "iNaturalist Research-grade Observations" kayıtları (topluluk kimliklendirmesi, en az iki kişi). Kayıtlar takson başına bütün kayıt aralığına eşit yayılan sayfalardan alındı; yalnız en eski/en yeni gözlemler değil.
3. Süzgeçler: FOTOĞRAF lisansı CC-BY-4.0 ya da CC0-1.0 olmayan, evcil/yetiştirilen kayıtlar ve 475 türlük "Türkiye Biyoçeşitlilik Fotoğrafları" setinde zaten bulunan gözlemler alınmadı. Gözlem başına tek fotoğraf; bir gözlemcinin bir türde en çok {GOZLEMCI_TAVANI} gözlemi. Sette hiçbir koordinat yoktur; konumu gözlemci ya da iNaturalist tarafından gizlenmiş kayıtların ülkesi de istatistiğe yazılmadı.
4. Görüntü: iNaturalist Open Data kovasından "medium" boy indirildi, en uzun kenar {EN_UZUN} px'e küçültüldü (değiştirilmiş eser). Tür içinde algısal özet (dHash) farkı {DHASH_ESIK} bit ya da daha az olan kopyalar atıldı. Kısa kenarı 160 px'den küçük fotoğraf alınmadı.
5. Denge: tür başına en çok {_n(tarif['tur_basina'])} fotoğraf; {tarif['en_az_tur']}'tan az uygun gözlemi olan tür setten çıkarıldı{(': ' + ', '.join(ozet.get('dusen_siniflar') or [])) if ozet.get('dusen_siniflar') else ''}.
6. Bölme: gözlemci düzeyinde (bir kişinin bütün fotoğrafları aynı bölümde), yaklaşık 70/20/10, sabit tohum."""


def set_readme(tarif: dict, ozet: dict, yontem: str) -> str:
    tr = {t["bilimsel"].replace(" ", "_"): t for t in tarif["turler"]}
    e = ozet["etiket_satiri_bolum_sinif"]
    tablo = "".join(
        f"| `{s}` | {tr.get(s, {}).get('tr', '')} | {tr.get(s, {}).get('not', '')} | "
        + " | ".join(_n(e.get(b, {}).get(s, 0)) for b in ("train", "val", "test")) + " |\n" for s in ozet["siniflar"])
    sinirlar = "".join(f"- {x}\n" for x in tarif["sinirlar"])
    g = ozet["goruntu_bolum"]
    lis = ", ".join(f"{k} {_n(v)}" for k, v in ozet.get("lisans_dagilimi", {}).items())
    ulke = ", ".join(f"{k} {_n(v)}" for k, v in ozet.get("ulke_ilk10", {}).items())
    return f"""# {tarif['ad']}

{tarif['aciklama']}

## Neden

{tarif['neden']}

## İçerik

- **{_n(ozet['goruntu_toplam'])} gerçek fotoğraf**, {len(ozet['siniflar'])} sınıf, her biri ayrı bir iNaturalist gözleminden (gözlem başına tek fotoğraf).
- Etiket türü: **görüntü sınıflandırma** (fotoğraf başına tek tür). Biçim: RGB JPEG, en uzun kenar {EN_UZUN} px, klasör = bilimsel ad.
- Bölümler: eğitim {_n(g.get('train', 0))}, doğrulama {_n(g.get('val', 0))}, test {_n(g.get('test', 0))}.
- Fotoğraf lisansları: {lis}. Ülke dağılımı (ilk 10): {ulke}. Türkiye payı: %{round(100 * ozet.get('tr_payi', 0))}.

| Sınıf | Türkçe ad | Not | Eğitim | Doğrulama | Test |
|---|---|---|--:|--:|--:|
{tablo}
## Yöntem

{yontem}

## Sınırlar

{sinirlar}- Etiketler iNaturalist topluluk kimliklendirmesidir (araştırma düzeyi); uzman denetimi yoktur, yakın türlerde hata olabilir.
- Fotoğraflar gözlemcilerin çektiği karelerdir: tür çoğu zaman ortadadır ve iyi ışıktadır. Tuzak, kamera kapanı ya da tarla kamerası görüntüsünde başarı düşer.
- Fotoğrafların çoğu Türkiye dışından olabilir (aynı türün dünyadaki kayıtları); Türkiye payı yukarıda yazılıdır.
- Bu bir tanıma yardımcısı veri setidir; ilaçlama, karantina, tedavi ya da yasal karar için tek başına kullanılmamalıdır.

## Lisans ve atıf

- Veri seti lisansı: **CC-BY-4.0** (CC0 fotoğraflar kendi başına CC0'dır).
- **Fotoğraf atfı zorunludur.** Her dosya `inat_<fotoğrafId>.jpg` adını taşır; `https://www.inaturalist.org/photos/<fotoğrafId>` sayfası fotoğrafçıyı ve lisansı gösterir. Tam atıf listesi (dosya, gözlem ve fotoğraf adresi, "(c) fotoğrafçı, lisans, via iNaturalist") set fabrikası deposunun `atif` sürümünde `{tarif['id']}-atif.csv.gz` dosyasındadır.
- Kaynak: iNaturalist (https://www.inaturalist.org) araştırma düzeyi gözlemleri; GBIF.org oluşum API'si ile listelendi (GBIF veri kümesi 50c9509d-22c7-4a22-a47d-8c48425ef4a7). Görüntüler iNaturalist Open Data (AWS Open Data) kovasından.
- Kişisel veri: sette koordinat, gözlemci adı ya da kullanıcı kimliği yoktur (atıf metni dışında).
- Üretim kodu (MIT): set fabrikası deposu, tarif kodu `{tarif['id']}`, motor `tarifler/gbif_foto.py`.
"""


SAGLIK_UYARISI = ("> **UYARI: Bu model zehirli/zehirsiz ayrımında ya da tıbbi kararda KULLANILMAZ. Isırık, sokma ya da "
                  "zehirlenmede 112'yi ve Ulusal Zehir Danışma Merkezi 114'ü arayın.**\n>\n"
                  "> *Warning: not for venomous/non-venomous decisions or any medical decision. In Türkiye call 112 and the "
                  "National Poison Information Centre 114.*\n\n")
SAGLIK_ESIGI = 0.70          # 19.12 koordinatör: yanlış tanıma zarar doğurabilir; otomatik yayım eşiği %70


def tarif_olustur(id, ad, aciklama, neden, amac, turler, model_adi, sinirlar, tur_basina=220, en_az_tur=60,
                  imgsz=224, epok=40, saglik=False) -> dict:
    """turler: [{"bilimsel": "Tuta absoluta", "tr": "domates güvesi", "not": "..."}]."""
    return {
        "id": id, "ad": ad, "aciklama": aciklama, "neden": neden, "amac": amac, "gorev": "classify",
        "turler": turler, "siniflar": [{"ad": t["bilimsel"].replace(" ", "_"), "tanim": t.get("tr", "")} for t in turler],
        "kaynaklar": [
            {"ad": "iNaturalist araştırma düzeyi gözlemleri (GBIF veri kümesi 50c9509d-22c7-4a22-a47d-8c48425ef4a7)",
             "url": "https://www.gbif.org/dataset/50c9509d-22c7-4a22-a47d-8c48425ef4a7", "lisans": "fotoğraf başına CC-BY-4.0 / CC0-1.0"},
            {"ad": "iNaturalist Open Data (AWS)", "url": "https://registry.opendata.aws/inaturalist-open-data/", "lisans": "fotoğraf başına CC-BY-4.0 / CC0-1.0"},
        ],
        "lisans": "CC-BY-4.0", "lisans_gorunen": "CC-BY-4.0 (fotoğraf başına atıf zorunlu)",
        "mimari": "yolo11s-cls", "imgsz": imgsz, "epok": epok, "model_adi": model_adi, "sinirlar": sinirlar,
        "tur_basina": tur_basina, "en_az_tur": en_az_tur,
        "yontem": yontem_metni, "readme": set_readme,
        "bolge_metni": "dünya geneli (Türkiye'de bulunan ya da Türkiye için riskli türler)",
        "goruntu_metni": "iNaturalist doğa fotoğrafı (yakın çekim, gözlemci fotoğrafı)",
        "goruntu_atfi": "iNaturalist gözlemcileri (CC-BY-4.0 / CC0-1.0, fotoğraf başına atıf listesi set kartında).",
        "goruntu_atfi_en": "Photos: iNaturalist observers (CC-BY-4.0 / CC0-1.0; per-photo attribution list linked in the dataset card).",
        "etiket_atfi": "iNaturalist topluluk kimliklendirmesi (araştırma düzeyi)",
        "etiket_atfi_en": "Labels: iNaturalist research-grade community identifications.",
        "etiket_notu": "Etiketler iNaturalist topluluk kimliklendirmesidir; yakın türlerde hata olabilir, doğrulama ölçüsü bu hatayı da içerir.",
        "cls_birim": "fotoğraf", "model_etiketleri": ["inaturalist", "tur-tanima", "turkiye"],
        **({"saglik_uyarisi": True, "uyari_ust": SAGLIK_UYARISI, "yayim_esigi": SAGLIK_ESIGI} if saglik else {}),
    }
