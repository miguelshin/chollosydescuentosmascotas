# -*- coding: utf-8 -*-
"""Reemplaza la descripción del cupón por la versión corregida."""
import json
from pathlib import Path

import bot_listener
import puente

p = json.loads(Path("data/propuesta.json").read_text(encoding="utf-8"))
if "salvaje" not in p["titulo"].lower():
    p["titulo"] = "Salvaje Base Adultos Salmón"
    p["tienda"] = "tiendanimal"
    p["promo"] = "50% en la 2ª unidad"
    p["precio"] = 8.99

nuevo = bot_listener.descripcion_cupon(p)
print("NUEVO TEXTO:\n", nuevo[:300], "...\n")

r = puente.enviar("fill", selector=".tiptap", valor=nuevo, delay=12)
print("fill:", r.get("ok"), r.get("error"))

puente.enviar("wait", ms=1500)
script = """JSON.stringify({
  texto: (document.querySelector('.tiptap')||{}).innerText.slice(0,120),
  botones: [...document.querySelectorAll('button')]
     .map(e => (e.textContent||'').trim()).filter(Boolean).slice(-12)
})"""
r2 = puente.enviar("eval", script=script)
print(r2.get("data") if r2.get("ok") else r2.get("error"))
