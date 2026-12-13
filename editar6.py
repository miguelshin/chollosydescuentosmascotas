# -*- coding: utf-8 -*-
"""Edita la descripción con esperas largas y guarda."""
import json
from pathlib import Path

import bot_listener
import puente

p = json.loads(Path("data/propuesta.json").read_text(encoding="utf-8"))
p.update({"titulo": "Salvaje Base Adultos Salmón", "tienda": "tiendanimal",
          "promo": "50% en la 2ª unidad", "precio": 8.99})
nuevo = bot_listener.descripcion_cupon(p)

print("click Descripción:", puente.enviar("click", texto="Descripción").get("ok"))
puente.enviar("wait", ms=4000)

r = puente.enviar("eval", script="JSON.stringify({url:location.href, tiptap:!!document.querySelector('.tiptap')})")
print("estado:", r.get("data"))

r = puente.enviar("fill", selector=".tiptap", valor=nuevo, delay=10)
print("fill:", r.get("ok"), r.get("error") or "")

puente.enviar("wait", ms=2000)
r = puente.enviar("eval", script="JSON.stringify({texto:(document.querySelector('.tiptap')||{}).innerText, botones:[...document.querySelectorAll('button')].map(e=>(e.textContent||'').trim()).filter(Boolean).slice(-10)})")
print("tras rellenar:", (r.get("data") or "")[:400])
