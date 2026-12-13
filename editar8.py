# -*- coding: utf-8 -*-
"""Guarda los cambios del cupón y verifica el resultado."""
import puente

print("click Actualizar:", puente.enviar("click", texto="Actualizar cupón").get("ok"))
puente.enviar("wait", ms=5000)

r = puente.enviar("eval", script="JSON.stringify({url:location.href, texto:(document.body.innerText||'').slice(0,200)})")
print(r.get("data") if r.get("ok") else r.get("error"))
