# -*- coding: utf-8 -*-
"""Envía a Telegram las 3 ofertas de Hill's con 20% en Kiwoko, como OFERTA."""
import re
from pathlib import Path

import requests
import yaml

import chollometro

BASE = Path(__file__).parent
ofertas = __import__("json").loads((BASE / "data" / "pending.json").read_text(encoding="utf-8"))

cfg = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))
token = cfg["telegram"]["bot_token"].strip()
chat = str(cfg["telegram"]["chat_id"]).strip()

sel = [d for d in ofertas
       if d.get("tienda") == "kiwoko"
       and "hill" in d["titulo"].lower()
       and "20" in (d.get("promo") or "")
       and "2ª" in (d.get("promo") or "")
       and not d.get("chollometro")]
print("seleccionadas:", len(sel))

enviadas = []
for d in sel[:3]:
    m = re.search(r"(\d{1,2})\s*%", d["promo"])
    pct = int(m.group(1)) if m else 20
    d["descuento"] = pct
    d["precio_anterior"] = round(d["precio"] / (1 - pct / 100), 2)

    texto = (
        "📋 CHOLLOMETRO — campos listos para pegar\n\n"
        f"TÍTULO ({len(chollometro.titulo_chollo(d))}/140):\n"
        f"{chollometro.titulo_chollo(d)}\n\n"
        f"PRECIO ACTUAL:\n{chollometro.eur(d['precio'])}\n\n"
        f"PRECIO HABITUAL:\n{chollometro.eur(d['precio_anterior'])}  (−{pct}%)\n\n"
        f"ENLACE ORIGINAL:\n{d['url']}\n\n"
        f"DESCRIPCIÓN:\n{chollometro.descripcion(d)}\n\n"
        "DISPONIBILIDAD: Online · Toda España"
    )
    r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                      timeout=25,
                      json={"chat_id": chat, "text": texto,
                            "disable_web_page_preview": True})
    print(" ", r.status_code, d["titulo"][:55], "| antes:", d["precio_anterior"])
    if r.status_code == 200:
        enviadas.append(d["id"])

if enviadas:
    for d in ofertas:
        if d["id"] in enviadas:
            d["chollometro"] = True
    (BASE / "data" / "pending.json").write_text(
        __import__("json").dumps(ofertas, ensure_ascii=False, indent=1), encoding="utf-8")
    print("enviadas:", len(enviadas))
