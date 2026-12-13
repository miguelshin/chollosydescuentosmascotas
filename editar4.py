# -*- coding: utf-8 -*-
"""Reintenta editar la descripción, verificando el editor antes de escribir."""
import json
from pathlib import Path

import bot_listener
import puente

p = json.loads(Path("data/propuesta.json").read_text(encoding="utf-8"))
p.update({"titulo": "Salvaje Base Adultos Salmón", "tienda": "tiendanimal",
          "promo": "50% en la 2ª unidad", "precio": 8.99})
nuevo = bot_listener.descripcion_cupon(p)

puente.enviar("goto", url="https://www.chollometro.com/cupones/50-en-la-2a-unidad-en-salvaje-tiendanimal-2114178/edit")
puente.enviar("wait", ms=3000)

print("click Editar:", puente.enviar("click", texto="Editar").get("ok"))
puente.enviar("wait", ms=2500)
print("click Descripción:", puente.enviar("click", texto="Descripción").get("ok"))
puente.enviar("wait", ms=2500)

r = puente.enviar("eval", script="JSON.stringify({tiptap: !!document.querySelector('.tiptap'), url: location.href})")
print("estado:", r.get("data"))

r = puente.enviar("fill", selector=".tiptap", valor=nuevo, delay=10)
print("fill:", r.get("ok"), r.get("error") or "")

puente.enviar("wait", ms=1500)
r = puente.enviar("eval", script="JSON.stringify({texto:(document.querySelector('.tiptap')||{}).innerText})")
print("resultado:", (r.get("data") or "")[:220])
