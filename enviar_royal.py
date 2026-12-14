# -*- coding: utf-8 -*-
"""Envía una oferta concreta de Tiendanimal en formato sin precios."""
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

d = next(o for o in ofertas
         if o.get("tienda") == "tiendanimal"
         and "royal canin maxi adult" in o["titulo"].lower())

pct = 30
unidad = d["precio"]
par = round(unidad + unidad * (1 - pct / 100), 2)
antes = round(unidad * 2, 2)
formato = d.get("formato") or ""

titulo = (f"Royal Canin Maxi Adult {formato} - 30% en la 2ª unidad en Tiendanimal").strip()
desc = (
    "En Tiendanimal, la segunda unidad de Royal Canin Maxi Adult está al 30%.\n\n"
    f"• Cuentas claras: la unidad sale a {chollometro.eur(unidad)} € y dos bolsas "
    f"se quedan en {chollometro.eur(par)} € frente a {chollometro.eur(antes)} €.\n"
    "• Hay que añadir dos unidades al carrito para que se aplique; en la primera "
    "no se descuenta nada.\n"
    f"• Formato: {formato or 'el indicado en la ficha'}.\n"
    "• Es pienso para perros adultos de razas grandes.\n\n"
    "Precio comprobado hoy y puede variar."
)

texto = ("📋 CHOLLOMETRO — sin campos de precio\n\n"
         f"TÍTULO ({len(titulo)}/140):\n{titulo}\n\n"
         f"ENLACE ORIGINAL:\n{d['url']}\n\n"
         f"DESCRIPCIÓN:\n{desc}\n\n"
         "TIPO: Otro · DISPONIBILIDAD: Online · Toda España")

r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage", timeout=25,
                  json={"chat_id": chat, "text": texto,
                        "disable_web_page_preview": True})
print(r.status_code, "|", titulo)
if r.status_code == 200:
    d["chollometro"] = True
    (BASE / "data" / "pending.json").write_text(
        json.dumps(ofertas, ensure_ascii=False, indent=1), encoding="utf-8")
