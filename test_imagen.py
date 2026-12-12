# -*- coding: utf-8 -*-
"""Prueba de envío de una oferta con imagen al chat privado."""
import json
from pathlib import Path

import requests
import yaml

cfg = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
token = cfg["telegram"]["bot_token"].strip()
chat = str(cfg["telegram"]["chat_id"]).strip()

oferta = {
    "titulo": "True Origins Wild Adult Pacific Salmón pienso para perros",
    "precio": 24.99,
    "precio_anterior": 49.98,
    "descuento": 50,
    "tienda": "kiwoko",
    "url": "https://www.kiwoko.com/",
    "imagen": ("https://m.media-amazon.com/images/I/71mCWLQkSzL._AC_UL320_.jpg"),
}

texto = (
    f"🔥 <b>¡{oferta['descuento']}% de descuento!</b>\n"
    f"<b>{oferta['titulo']}</b>\n"
    f"💶 Antes <s>{oferta['precio_anterior']:.2f} €</s> → <b>{oferta['precio']:.2f} €</b>\n"
    f"🏪 {oferta['tienda'].capitalize()}\n"
    f'👉 <a href="{oferta["url"]}">Consigue la oferta</a>'
)

print("1) Probando envío como FOTO...")
r = requests.post(f"https://api.telegram.org/bot{token}/sendPhoto",
                  json={"chat_id": chat, "photo": oferta["imagen"],
                        "caption": texto, "parse_mode": "HTML"}, timeout=30)
print("   HTTP", r.status_code)
if r.status_code != 200:
    print("   ", r.text[:200])
    print("2) Reintentando como TEXTO...")
    r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                      json={"chat_id": chat, "text": texto,
                            "parse_mode": "HTML"}, timeout=20)
    print("   HTTP", r.status_code, r.text[:150])
else:
    print("   ✅ foto enviada")
