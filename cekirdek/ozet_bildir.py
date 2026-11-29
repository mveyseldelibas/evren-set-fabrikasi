"""Günlük Telegram özeti (29.11, sahip: "boş kalanları her gün otomatik doldur, Telegram'da bildir").

TELEGRAM_BOT_TOKEN ve TELEGRAM_CHAT_ID ortamda yoksa hiçbir şey göndermez. Günde bir kez, 23:00 TSİ'den sonraki ilk
doldurma koşusunda gönderilir. Gün içinde ilk görülen puan durum/ozet.json'a yazılır; özet farkı ondan hesaplar.
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

import requests

from cekirdek import iyilestir


def _gonder(metin: str) -> bool:
    t, c = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not (t and c):
        return False
    r = requests.post(f"https://api.telegram.org/bot{t}/sendMessage", json={"chat_id": c, "text": metin[:3900]}, timeout=30)
    return r.ok


def gonder_gerekirse(api, f) -> None:
    try:
        s = api.kazanc_ozeti()
    except Exception:
        return
    puan = s.get("tier_points")
    tsi = datetime.now(timezone.utc) + timedelta(hours=3)
    sayac = f.d.ozet["gunluk"].get(tsi.date().isoformat(), {})
    gun = f.d.ozet.setdefault("telegram_gunluk", {}).setdefault(tsi.date().isoformat(), {})   # sayılar dışı alanlar ayrı
    gun.setdefault("puan_ilk", puan)
    if tsi.hour < 23 or gun.get("telegram"):
        f.gonder()
        return
    bugun, calisan = iyilestir.is_durumu(api)
    iyi = [o for o in f.d.kuyruk["ogeler"] if (o.get("iyi") or {}).get("zaman", "")[:10] == datetime.now(timezone.utc).date().isoformat()]
    gecen = [o["id"] for o in f.d.kuyruk["ogeler"] if (o.get("iyi") or {}).get("durum") == "gecti"]
    bekleyen = sum(1 for o in f.d.kuyruk["ogeler"] if o["durum"] == "bekliyor")
    fark = (puan - gun["puan_ilk"]) if isinstance(puan, (int, float)) and isinstance(gun.get("puan_ilk"), (int, float)) else None
    metin = "\n".join([
        f"EVREN günlük özet ({tsi.date().isoformat()})",
        f"Puan: {puan}" + (f" (bugün {fark:+})" if fark is not None else ""),
        f"Eğitim: bugün {bugun}/20 başladı, şu an {calisan} çalışıyor; iyileştirme {len(iyi)}",
        f"Yayım: set {sayac.get('set_yayin', 0)}/10, model {sayac.get('model_yayin', 0)}/10",
        f"Etiket kaydı: {s.get('today_annotation_count')} · CR bugün {s.get('today_earned_cr')}",
        f"Kuyrukta bekleyen tarif: {bekleyen}" + (f" · iyileştirmesi geçen: {', '.join(gecen)}" if gecen else ""),
    ])
    if _gonder(metin):
        gun["telegram"] = tsi.isoformat(timespec="minutes")
    f.gonder()
