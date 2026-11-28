"""İşletme adı → tür modelini tarayıcıda çalışacak küçük biçime aktarır (bulutta; yerelde RAM yetmez).

Model: mvdelibas/tr-isletme-adi-tur-siniflandirici (TF-IDF char_wb 2-5 + lojistik regresyon).
Ağırlıklar en etkili K özelliğe budanır ve sınıf başına int8'e nicelenir; L2 normu için bütün sözlük ve idf korunur.
Her K için test doğruluğu ölçülür; özgüne en çok 1 puan uzak en küçük K seçilir.
Çıktı: <cikti>/{sozluk.txt, idf.f32, agirlik.i8, olcek.f32, sabit.f32, siniflar.json, bilgi.json}
Kullanım: python araclar/poi_tarayici_aktar.py <cikti>
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

import numpy as np


def norm(s: str) -> str:
    s = unicodedata.normalize("NFC", s).replace("İ", "i").replace("I", "ı").lower()
    return re.sub(r"\s+", " ", s).strip()


import __main__  # noqa: E402

__main__.norm = norm  # model __main__.norm ile kaydedildi

import joblib  # noqa: E402
from huggingface_hub import hf_hub_download, list_repo_files  # noqa: E402


def main(cikti: Path):
    cikti.mkdir(parents=True, exist_ok=True)
    m = joblib.load(hf_hub_download("mvdelibas/tr-isletme-adi-tur-siniflandirici", "poi_tur_siniflandirici.joblib"))
    vek, lr = m.steps[0][1], m.steps[-1][1]
    dosyalar = list_repo_files("mvdelibas/tr-osm-isletme-turu", repo_type="dataset")
    test = [f for f in dosyalar if "test" in f.lower() and f.endswith((".jsonl", ".json", ".parquet"))][0]
    yol = hf_hub_download("mvdelibas/tr-osm-isletme-turu", test, repo_type="dataset")
    if yol.endswith(".parquet"):
        import pandas as pd
        T = pd.read_parquet(yol).to_dict("records")
    else:
        T = [json.loads(l) for l in open(yol, encoding="utf-8") if l.strip()]
    adlar, y = [o["ad"] for o in T], np.array([o["sinif"] for o in T])
    X = vek.transform(adlar).tocsc()
    W, b = lr.coef_.astype(np.float32), lr.intercept_.astype(np.float32)
    siniflar = list(lr.classes_)
    tam = float((lr.classes_[np.asarray((X @ W.T) + b).argmax(1)] == y).mean())
    print("özgün doğruluk", round(tam, 4), "özellik", W.shape[1], flush=True)
    onem = np.abs(W).max(0)
    sira = np.argsort(-onem)
    sonuc = {}
    for K in (20000, 40000, 60000, 100000, 150000):
        sec = sira[:K]
        Ws = W[:, sec]
        olcek = (np.abs(Ws).max(1) / 127.0).astype(np.float32)
        Q = np.clip(np.round(Ws / olcek[:, None]), -127, 127).astype(np.int8)
        S = np.asarray(X[:, sec] @ (Q.astype(np.float32) * olcek[:, None]).T) + b
        d = float((lr.classes_[S.argmax(1)] == y).mean())
        sonuc[K] = d
        print("K", K, "doğruluk", round(d, 4), flush=True)
    K = min([k for k, d in sonuc.items() if d >= tam - 0.01] or [max(sonuc)])
    sec = sira[:K]
    Ws = W[:, sec]
    olcek = (np.abs(Ws).max(1) / 127.0).astype(np.float32)
    Q = np.clip(np.round(Ws / olcek[:, None]), -127, 127).astype(np.int8)
    # sözlük: önce seçilen K özellik (ağırlıklı), sonra geri kalanlar (yalnız idf, norm için)
    ters = {i: t for t, i in vek.vocabulary_.items()}
    kalan = np.setdiff1d(np.arange(W.shape[1]), sec)
    duzen = np.concatenate([sec, kalan])
    for t in (ters[i] for i in duzen):
        assert "\n" not in t
    (cikti / "sozluk.txt").write_text("\n".join(ters[i] for i in duzen), encoding="utf-8")
    vek.idf_[duzen].astype(np.float32).tofile(cikti / "idf.f32")
    # satır düzeni: özellik başına 118 sınıf (JS'te özellik → sınıf vektörü erişimi kolay)
    np.ascontiguousarray(Q.T).tofile(cikti / "agirlik.i8")
    olcek.tofile(cikti / "olcek.f32")
    b.tofile(cikti / "sabit.f32")
    (cikti / "siniflar.json").write_text(json.dumps(siniflar, ensure_ascii=False), encoding="utf-8")
    bilgi = {"K": int(K), "ozellik": int(W.shape[1]), "sinif": len(siniflar), "ozgun_dogruluk": tam,
             "budanmis_dogruluk": sonuc[K], "denemeler": {str(k): v for k, v in sonuc.items()},
             "ngram": list(vek.ngram_range), "sublinear_tf": bool(vek.sublinear_tf), "test_oge": len(adlar)}
    (cikti / "bilgi.json").write_text(json.dumps(bilgi, ensure_ascii=False, indent=1), encoding="utf-8")
    # JS ile karşılaştırma için örnek tahminler
    ornek = ["Yıldız Eczanesi", "Kardeşler Oto Lastik", "Merkez Fırın", "Güneş Kırtasiye", "Hacı Bekir"]
    S = np.asarray(vek.transform(ornek)[:, sec] @ (Q.astype(np.float32) * olcek[:, None]).T) + b
    (cikti / "ornek.json").write_text(json.dumps({a: siniflar[int(s.argmax())] for a, s in zip(ornek, S)},
                                                 ensure_ascii=False), encoding="utf-8")
    print(json.dumps(bilgi, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
