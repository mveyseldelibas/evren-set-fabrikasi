"""Commons fotoğraflarının görüntü denetimi: açık bir görüntü-metin modeli (LAION CLIP ViT-L/14, MIT) her fotoğrafı temanın sınıf
tarifleri ve genel 'alakasız' tariflerle karşılaştırır. Etiketi DEĞİŞTİRMEZ; yalnız konusu tutmayan fotoğrafı atar. 31.12.2026.

Neden: yerel pilotta kategori ağacından gelen fotoğrafların %15-40'ı konu dışıydı (kale yerine manzara, gemi yerine Sidney Operası).
Kural: tema sınıflarının toplam olasılığı >= TEMA_ESIK ve fotoğrafın kendi sınıfı temada ilk ILK_N içinde.
"""
from __future__ import annotations

import os
import subprocess
import sys

import cv2
import numpy as np

MODEL = "laion/CLIP-ViT-L-14-laion2B-s32B-b82K"
TEMA_ESIK, ILK_N = 0.70, 2
ESIK = {"commons_tr_tarihi_yapilar": 0.85}      # 31.12 tam denemede %20-25 konu dışı kaldı: daha sıkı
GENEL = ["a photo of people", "a landscape with hills and sky", "a city street", "the interior of a room", "a drawing or a diagram", "a page of text or a document",
         "a museum display case", "a sign with text", "a close-up of a small detail", "an animal", "plants and trees", "food on a table", "a car", "a ruined wall"]
# tema -> (sınıf tarifi kalıbı, {sınıf: İngilizce ad}, temaya özgü alakasız tarifler, ILK_N)
T = {
    "commons_tr_tarihi_yapilar": ("a photo of {} from outside", dict(cami="a mosque", kilise="a church", kale="a castle or fortress", tarihi_kopru="an old stone arch bridge", cesme="a historic stone water fountain", hamam="a historic Turkish bath building with domes", turbe="a tomb building, turbe", kervansaray="a caravanserai or han with a courtyard", medrese="a madrasa building", saat_kulesi="a clock tower"),
        ["a modern apartment building", "the interior of a mosque", "the interior of a church", "a lake or a river", "a modern highway"], 1),
    "commons_islam_mimari_ogeleri": ("a photo of {}", dict(minare="a minaret of a mosque", sadirvan="an ablution fountain in a mosque courtyard", mihrap="a mihrab niche inside a mosque", minber="a minbar pulpit with stairs inside a mosque", tac_kapi="an ornate stone portal of an Islamic building", kubbe="a dome of a mosque"), ["a modern building"], 2),
    "commons_mineraller": ("a photo of {}, a mineral specimen", dict(kuvars="quartz crystals", kalsit="calcite crystals", pirit="golden metallic pyrite cubes", florit="fluorite crystals", malahit="green malachite", hematit="hematite", galen="silvery metallic galena cubes", jips="gypsum or selenite crystals", barit="baryte crystals", sfalerit="sphalerite crystals"),
        ["a building", "gravel on the ground", "a cave", "a polished stone slab or tile", "a stone sculpture", "a mine or a quarry", "a bench"], 4),
    "commons_kayaclar": ("a photo of {} rock", dict(granit="granite", bazalt="basalt", mermer="marble", kirectasi="limestone", kumtasi="sandstone", obsidyen="black glassy obsidian", gnays="banded gneiss", sist="schist", tuf="volcanic tuff", traverten="travertine"),
        ["a building", "a stone sculpture", "a staircase", "a waterfall", "a road"], 4),
    "commons_muzik_aletleri": ("a photo of {}, a musical instrument", dict(gitar="a guitar", keman="a violin", flut="a flute", klarnet="a clarinet", trompet="a trumpet", akordeon="an accordion", piyano="a piano", saksafon="a saxophone", arp="a harp"), ["a concert stage", "a building", "a person singing"], 1),
    "commons_gemi_turleri": ("a photo of {} on the water", dict(konteyner_gemisi="a container ship", petrol_tankeri="an oil tanker ship", feribot="a ferry", kruvazor="a cruise ship", romorkor="a tugboat", yelkenli_yat="a sailing yacht", motor_yat="a motor yacht", balikci_teknesi="a fishing vessel", katamaran="a catamaran", lng_gemisi="an LNG carrier ship with spherical tanks", buzkiran="an icebreaker ship", kanatli_vapur="a paddle steamer"),
        ["an opera house", "a harbour building", "an engine room", "a ship's deck", "a bridge over a river"], 3),
    "commons_ucak_helikopter": ("a photo of {}", dict(airbus_a320="an Airbus A320 airliner", airbus_a330="an Airbus A330 airliner", airbus_a380="an Airbus A380 double-deck airliner", boeing_737="a Boeing 737 airliner", boeing_747="a Boeing 747 airliner", boeing_777="a Boeing 777 airliner", boeing_787="a Boeing 787 airliner", atr_72="an ATR 72 turboprop airliner", embraer_190="an Embraer 190 jet airliner", cessna_172="a small Cessna 172 propeller plane", robinson_r44="a Robinson R44 helicopter", bell_206="a Bell 206 helicopter"),
        ["an airport terminal building", "an aircraft cabin with seats", "a cockpit", "a jet engine", "an aerial view of the ground"], 4),
    "commons_is_makineleri": ("a photo of {}, a construction machine", dict(ekskavator="an excavator", dozer="a bulldozer", forklift="a forklift", kule_vinc="a tower crane", mobil_vinc="a mobile crane truck", yol_silindiri="a road roller", beton_mikseri="a concrete mixer", kazici_yukleyici="a backhoe loader", damperli_kamyon="a dump truck", beton_pompasi="a concrete pump truck with a boom", kazik_cakma="a pile driver", sepetli_platform="an aerial work platform, cherry picker"),
        ["a building under construction", "a finished building", "a warehouse", "a pile of earth"], 1),
    "commons_tarim_makineleri": ("a photo of {}, farm machinery", dict(traktor="a tractor", bicerdover="a combine harvester", pulluk="a plough", balya_makinesi="a round baler", mibzer="a seed drill", patates_hasat="a potato harvester", gubre_dagitici="a manure spreader", kultivator="a field cultivator", yagmurlama_sulama="an irrigation sprinkler system in a field"),
        ["an empty field", "a barn", "hay bales in a field", "a potted plant"], 2),
    "commons_mimari_uslup": ("a photo of {} from outside", dict(gotik="a Gothic building", barok="a Baroque building", romanesk="a Romanesque building", ronesans="a Renaissance building", neoklasik="a Neoclassical building", art_nouveau="an Art Nouveau building", art_deco="an Art Deco building", brutalist="a Brutalist concrete building", modernist="a Modernist building", postmodern="a Postmodern building", gotik_canlanma="a Gothic Revival building"),
        ["a statue", "a painting", "furniture"], 4),
    "commons_el_aletleri": ("a photo of {}, a hand tool", dict(cekic="a hammer", tornavida="a screwdriver", pense="a pair of pliers", anahtar="a wrench or spanner", testere="a hand saw", rende="a hand plane for wood", keski="a chisel", balta="an axe", mengene="a vise or clamp", kurek="a shovel"), ["a building", "a machine", "a workshop"], 1),
}

from tarifler.commons_temalari2 import IKINCI  # noqa: E402
T.update({k: v["denetim"] for k, v in IKINCI.items()})


class Denetci:
    def __init__(self, tema: str, siniflar: list[dict]):
        kalip, ad, ek, self.ilk = T[tema]; self.esik = ESIK.get(tema, TEMA_ESIK)
        eksik = [s["ad"] for s in siniflar if s["ad"] not in ad]
        if eksik:
            raise RuntimeError(f"görüntü denetimi tarifi eksik: {eksik}")
        self.sinif = [s["ad"] for s in siniflar]
        try:
            import torch, transformers  # noqa: F401,E401
        except ImportError:
            if not os.environ.get("CI"):
                raise
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "torch", "--index-url", "https://download.pytorch.org/whl/cpu"], check=True)
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "transformers>=4.45,<6"], check=True)
        import torch
        from transformers import AutoTokenizer, CLIPModel
        self.t = torch
        self.m = CLIPModel.from_pretrained(MODEL).eval()
        metin = [kalip.format(ad[s]) for s in self.sinif] + ek + GENEL
        with torch.no_grad():
            z = self.m.get_text_features(**AutoTokenizer.from_pretrained(MODEL)(metin, padding=True, return_tensors="pt"))
            z = getattr(z, "pooler_output", z)
            self.z = z / z.norm(dim=-1, keepdim=True)

    def olasilik(self, g: list[np.ndarray]) -> np.ndarray:
        """BGR görüntüler -> [n, sınıf + alakasız] olasılık. Kare kırpma yok: bütün görüntü 224'e sığdırılır (kenar dolgusu gri)."""
        x = np.full((len(g), 224, 224, 3), 127, np.uint8)
        for i, a in enumerate(g):
            h, w = a.shape[:2]; o = 224 / max(h, w); r = cv2.resize(a, (max(1, round(w * o)), max(1, round(h * o))), interpolation=cv2.INTER_AREA)
            y0, x0 = (224 - r.shape[0]) // 2, (224 - r.shape[1]) // 2; x[i, y0:y0 + r.shape[0], x0:x0 + r.shape[1]] = r[..., ::-1]
        v = (x / 255.0 - [0.48145466, 0.4578275, 0.40821073]) / [0.26862954, 0.26130258, 0.27577711]
        with self.t.no_grad():
            f = self.m.get_image_features(pixel_values=self.t.tensor(v.transpose(0, 3, 1, 2), dtype=self.t.float32)); f = getattr(f, "pooler_output", f)
            f = f / f.norm(dim=-1, keepdim=True)
            return (self.m.logit_scale.exp() * f @ self.z.T).softmax(-1).numpy()

    def gecer(self, p: np.ndarray, sinif: str) -> bool:
        n = len(self.sinif)
        return karar(p, n, self.sinif.index(sinif), self.ilk, self.esik)


def karar(p: np.ndarray, n: int, i: int, ilk: int, esik: float = TEMA_ESIK) -> bool:
    return float(p[:n].sum()) >= esik and int((p[:n] > p[i]).sum()) < ilk
