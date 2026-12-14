# -*- coding: utf-8 -*-
"""Envía ofertas de Tiendanimal en el formato correcto (promo sin precios)."""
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

cand = [d for d in ofertas
        if d.get("tienda") == "tiendanimal"
        and not d.get("chollometro")
        and d.get("estado") not in ("caducada", "descartada")
        and (d.get("promo") or d.get("descuento"))]
cand.sort(key=lambda d: (-(d.get("descuento") or 0), d.get("precio") or 0))

enviadas = 0
for d in cand:
    if enviadas >= 2:
        break
    formato = d.get("formato") or ""
    if d.get("promo"):
        pct = re.search(r"(\d{1,2})\s*%", d["promo"])
        pct = int(pct.group(1)) if pct else None
        if not pct:
            continue
        unidad = d["precio"]
        par = round(unidad + unidad * (1 - pct / 100), 2)
        antes = round(unidad * 2, 2)
        titulo = (f"{chollometro.limpiar(d['titulo'])[:65]} "
                  f"{formato} - {pct}% en la 2ª unidad").strip()
        desc = (f"En {d['tienda'].capitalize()}, la segunda unidad está al {pct}%.\n\n"
                f"• Cuentas claras: la unidad sale a {chollometro.eur(unidad)} €, y dos "
                f"se quedan en {chollometro.eur(par)} € frente a "
                f"{chollometro.eur(antes)} €.\n"
                f"• Hay que añadir dos unidades al carrito para que se aplique.\n"
                f"• Formato: {formato or 'el indicado en la ficha'}.\n\n"
                f"Precio comprobado hoy y puede variar.")
        texto = ("📋 CHOLLOMETRO — sin campos de precio\n\n"
                 f"TÍTULO ({len(titulo)}/140):\n{titulo}\n\n"
                 f"ENLACE ORIGINAL:\n{d['url']}\n\n"
                 f"DESCRIPCIÓN:\n{desc}\n\n"
                 "TIPO: Otro · DISPONIBILIDAD: Online · Toda España")
    else:
        titulo = chollometro.titulo_chollo(d)
        texto = ("📋 CHOLLOMETRO — campos listos para pegar\n\n"
                 f"TÍTULO ({len(titulo)}/140):\n{titulo}\n\n"
                 f"PRECIO ACTUAL:\n{chollometro.eur(d['precio'])}\n\n"
                 f"PRECIO HABITUAL:\n{chollometro.eur(d.get('precio_anterior') or 0)}\n\n"
                 f"ENLACE ORIGINAL:\n{d['url']}\n\n"
                 f"DESCRIPCIÓN:\n{chollometro.descripcion(d)}\n\n"
                 "DISPONIBILIDAD: Online · Toda España")

    r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage", timeout=25,
                      json={"chat_id": chat, "text": texto,
                            "disable_web_page_preview": True})
    print(r.status_code, "|", titulo[:75])
    if r.status_code == 200:
        d["chollometro"] = True
        enviadas += 1

if enviadas:
    (BASE / "data" / "pending.json").write_text(
        json.dumps(ofertas, ensure_ascii=False, indent=1), encoding="utf-8")
    print("enviadas:", enviadas)
