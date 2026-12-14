# -*- coding: utf-8 -*-
"""Reenvía la propuesta de Nath corregida."""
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

d = next(x for x in ofertas
         if x["tienda"] == "kiwoko" and "Nath Adult Sterilised Pollo" in x["titulo"])

formato = d.get("formato") or "2 kg"
pct = 50
unidad = d["precio"]
par = round(unidad + unidad * (1 - pct / 100), 2)
antes = round(unidad * 2, 2)

titulo = f"{chollometro.limpiar(d['titulo'])[:70]} {formato} - {pct}% en la 2ª unidad"
desc = (
    "En Kiwoko, la 2ª unidad al 50% se aplica SOLO en el saco de 2 kg.\n\n"
    "• Cuentas claras: la unidad de 2 kg sale a 16,99 €; dos bolsas se quedan en "
    "25,49 € frente a 33,98 €.\n"
    "• Otros tamaños (revisar antes de comprar): 400 g a 4,99 € (-40% 2ª ud); "
    "4 kg a 29,99 € (-40% 2ª ud); 10 kg a 44,99 € (-40% 2ª ud).\n"
    "• Hay que añadir dos unidades del mismo tamaño al carrito.\n\n"
    "Precio comprobado hoy y puede variar."
)

texto = ("🔁 PROPUESTA CORREGIDA (la anterior tenía mal el tamaño)\n\n"
         f"TÍTULO ({len(titulo)}/140):\n{titulo}\n\n"
         f"PRECIO ACTUAL (2 uds. de 2 kg):\n{chollometro.eur(par)}\n\n"
         f"PRECIO HABITUAL (2 uds. de 2 kg):\n{chollometro.eur(antes)}\n\n"
         f"ENLACE:\n{d['url']}\n\n"
         f"DESCRIPCIÓN:\n{desc}")

r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage", timeout=25,
                  json={"chat_id": chat, "text": texto,
                        "disable_web_page_preview": True})
print(r.status_code)
