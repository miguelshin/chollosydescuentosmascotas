# -*- coding: utf-8 -*-
"""Pasa a Revisión y busca el botón de guardar."""
import puente

print("click Revisión:", puente.enviar("click", texto="Revisión").get("ok"))
puente.enviar("wait", ms=3000)

r = puente.enviar("eval", script="JSON.stringify({url:location.href, botones:[...document.querySelectorAll('button')].map(e=>(e.textContent||'').trim()).filter(Boolean)})")
print(r.get("data"))
