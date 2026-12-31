"""Bir Commons temasını tam ölçekte kurar, YÜKLEMEZ; tutulan ve atılan fotoğraflardan etiketli örnek sayfaları çıkarır.
COMMONS_DENEME=1 python araclar/commons_deneme.py <tema> <cikti>"""
import json, os, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cv2, numpy as np
from tarifler import commons_temalari

os.environ["COMMONS_DENEME"] = "1"
tid, c = sys.argv[1], Path(sys.argv[2]); c.mkdir(parents=True, exist_ok=True)
t = commons_temalari.tarif(tid)
from tarifler import commons_foto
is_ = c / "is"; is_.mkdir(exist_ok=True)
o = commons_foto.hazirla(t, is_)


def sayfa(dosyalar, yol, sutun=10, k=150):
    satir = []
    for ad, ds in dosyalar:
        s = np.full((k + 18, sutun * k, 3), 255, np.uint8)
        cv2.putText(s, ad, (3, 13), cv2.FONT_HERSHEY_SIMPLEX, .45, (0, 0, 0), 1)
        for i, d in enumerate(ds[:sutun]):
            g = cv2.imread(str(d)); h, w = g.shape[:2]; q = min((k - 4) / h, (k - 4) / w); g = cv2.resize(g, (int(w * q), int(h * q)))
            s[18:18 + g.shape[0], i * k:i * k + g.shape[1]] = g
        satir.append(s)
    if satir:
        cv2.imwrite(str(yol), np.vstack(satir), [cv2.IMWRITE_JPEG_QUALITY, 80])


r = random.Random(7)
kar = lambda x: (r.shuffle(x), x)[1]
sayfa([(a, kar(sorted(is_.glob(f"images/*/{a}/*.jpg")))) for a in o["siniflar"]], c / f"{tid}_tutulan.jpg")
e = c / "is_elenen"
sayfa([(d.name, sorted(d.glob("*.jpg"))) for d in sorted(e.glob("*"))] if e.exists() else [], c / f"{tid}_elenen.jpg")
s = o["atlanan_ve_sayaclar"]
(c / f"{tid}.json").write_text(json.dumps({"toplam": o["goruntu_toplam"], "bolum_sinif": o["etiket_satiri_bolum_sinif"], "dusen": o["dusen_nedenleri"], "sayac": s}, ensure_ascii=False, indent=1), encoding="utf-8")
print(tid, o["goruntu_toplam"], "konu disi", s.get("konu_disi"), "dusen", o["dusen_nedenleri"])
