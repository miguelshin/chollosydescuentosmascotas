# -*- coding: utf-8 -*-
"""Envía un lote de ofertas de Kiwoko/Tiendanimal con el formato acordado."""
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

MARCAS = ("royal canin", "hill", "purina", "advance", "true origins", "nath",
          "acana", "orijen", "taste of the wild", "iams", "eukanuba", "ultima",
          "criadores", "nature's variety", "salvaje", "sanicat", "catit")

cand = [d for d in ofertas
        if d.get("tienda") in ("kiwoko", "tiendanimal")
        and not d.get("chollometro")
        and d.get("estado") not in ("caducada", "descartada")
        and (d.get("precio") or 0) >= 10
        and (d.get("promo") or (d.get("descuento") or 0) >= 20)
        and any(m in d["titulo"].lower() for m in MARCAS)]


def puntuacion(d):
    if d.get("promo"):
        m = re.search(r"(\d{1,2})\s*%", d["promo"])
        return int(m.group(1)) if m else 15
    return d.get("descuento") or 0


cand.sort(key=lambda d: -puntuacion(d))

enviadas = 0
for d in cand:
    if enviadas >= 3:
        break
    formato = d.get("formato") or ""
    nombre = chollometro.limpiar(d["titulo"])

    if d.get("promo"):
        pct = puntuacion(d)
        unidad = d["precio"]
        par = round(unidad + unidad * (1 - pct / 100), 2)
        antes = round(unidad * 2, 2)
        titulo = (f"{nombre[:70]} {formato} - {pct}% en la 2ª unidad").replace("  ", " ")
        desc = (f"En {d['tienda'].capitalize()}, la segunda unidad está al {pct}%.\n\n"
                f"• Cuentas claras: la unidad sale a {chollometro.eur(unidad)} € y dos "
                f"se quedan en {chollometro.eur(par)} € frente a "
                f"{chollometro.eur(antes)} €.\n"
                "• Hay que añadir dos unidades al carrito para que se aplique.\n"
                f"• Formato: {formato or 'el indicado en la ficha'}.\n\n"
                "Precio comprobado hoy y puede variar.")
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
    print(r.status_code, "|", titulo[:78])
    if r.status_code == 200:
        d["chollometro"] = True
        enviadas += 1

if enviadas:
    (BASE / "data" / "pending.json").write_text(
        json.dumps(ofertas, ensure_ascii=False, indent=1), encoding="utf-8")
    print("enviadas:", enviadas)
