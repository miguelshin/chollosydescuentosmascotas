# -*- coding: utf-8 -*-
"""Reenvía las ofertas de Hill's con 2ª unidad al 20%, con el cálculo correcto."""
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

print("encontradas:", len(sel))
for d in sel[:3]:
    pct = int(re.search(r"(\d{1,2})", d["promo"]).group(1))
    unidad = d["precio"]
    par = round(unidad + unidad * (1 - pct / 100), 2)
    par_antes = round(unidad * 2, 2)
    formato = d.get("formato") or ""

    titulo = (f"{d['titulo'][:70]} {('(' + formato + ')') if formato else ''} "
              f"2 uds. por {chollometro.eur(par)} €").strip()

    desc = (
        f"En Kiwoko, la segunda unidad de este pienso está al {pct}%, "
        f"así que dos bolsas salen mejor de precio.\n\n"
        f"• Cuentas claras: la unidad cuesta {chollometro.eur(unidad)} €, pero dos "
        f"unidades se quedan en {chollometro.eur(par)} € frente a "
        f"{chollometro.eur(par_antes)} € ({pct // 2}% de ahorro real).\n"
        f"• Ojo al tamaño: el precio corresponde al formato {formato or 'indicado'} "
        f"y el descuento se aplica en la 2.ª unidad, no en la primera.\n"
        f"• Es una dieta veterinaria: conviene confirmar con el veterinario que es "
        f"la fórmula adecuada antes de comprar.\n\n"
        f"Precio comprobado hoy y puede variar."
    )

    texto = (
        "📋 CHOLLOMETRO — campos listos para pegar\n\n"
        f"TÍTULO ({len(titulo)}/140):\n{titulo}\n\n"
        f"PRECIO ACTUAL (2 uds.):\n{chollometro.eur(par)}\n\n"
        f"PRECIO HABITUAL (2 uds.):\n{chollometro.eur(par_antes)}\n\n"
        f"ENLACE ORIGINAL:\n{d['url']}\n\n"
        f"DESCRIPCIÓN:\n{desc}\n\n"
        "DISPONIBILIDAD: Online · Toda España"
    )
    r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                      timeout=25, json={"chat_id": chat, "text": texto,
                                        "disable_web_page_preview": True})
    print(" ", r.status_code, "|", titulo[:70])
