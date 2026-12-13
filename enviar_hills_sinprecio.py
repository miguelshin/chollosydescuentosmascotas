# -*- coding: utf-8 -*-
"""Reenvía las 3 de Hill's en el formato nuevo: sin campos de precio."""
import json
import re
from pathlib import Path

import requests
import yaml

import chollometro

BASE = Path(__file__).parent
ofertas = json.loads((BASE / "data" / "pending.json").read_text(encoding="utf-8"))
cfg = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))
token = cfg["telegram"]["bot_token"].strip()
chat = str(cfg["telegram"]["chat_id"]).strip()

sel = [d for d in ofertas
       if d.get("tienda") == "kiwoko"
       and "hill" in d["titulo"].lower()
       and "20" in (d.get("promo") or "")
       and "2ª" in (d.get("promo") or "")]

for d in sel[:3]:
    pct = int(re.search(r"(\d{1,2})", d["promo"]).group(1))
    unidad = d["precio"]
    par = round(unidad + unidad * (1 - pct / 100), 2)
    antes = round(unidad * 2, 2)
    formato = d.get("formato") or ""

    titulo = (f"{d['titulo'][:65]}{' ' + formato if formato else ''} - "
              f"{pct}% en la 2ª unidad")
    desc = (
        f"En Kiwoko, la segunda unidad de este pienso está al {pct}%.\n\n"
        f"• Cuentas claras: la unidad sale a {chollometro.eur(unidad)} €, y dos "
        f"bolsas se quedan en {chollometro.eur(par)} € frente a "
        f"{chollometro.eur(antes)} €.\n"
        f"• El descuento se aplica en la segunda unidad, no en la primera, así que "
        f"hay que añadir dos al carrito.\n"
        f"• Formato: {formato or 'el indicado en la ficha'}.\n"
        f"• Es una dieta veterinaria: confirma con tu veterinario que es la fórmula "
        f"adecuada.\n\n"
        f"Precio comprobado hoy y puede variar."
    )

    texto = ("📋 CHOLLOMETRO — sin campos de precio\n\n"
             f"TÍTULO ({len(titulo)}/140):\n{titulo}\n\n"
             f"ENLACE ORIGINAL:\n{d['url']}\n\n"
             f"DESCRIPCIÓN:\n{desc}\n\n"
             "TIPO: Otro  ·  DISPONIBILIDAD: Online · Toda España")

    r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                      timeout=25, json={"chat_id": chat, "text": texto,
                                        "disable_web_page_preview": True})
    print(" ", r.status_code, "|", titulo[:70])
