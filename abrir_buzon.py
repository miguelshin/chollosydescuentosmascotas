# -*- coding: utf-8 -*-
"""Abre el buzón y busca el enlace a la oferta en moderación."""
import json

import puente

puente.enviar("goto", url="https://www.chollometro.com/")
r = puente.enviar("click", texto="Buzón")
print("click buzón:", r.get("ok"), r.get("data") or r.get("error"))

script = """JSON.stringify({
  url: location.href,
  enlaces: [...document.querySelectorAll('a')]
     .map(a => ({t:(a.textContent||'').trim().slice(0,70), h:a.getAttribute('href')}))
     .filter(o => o.h && o.h.includes('/ofertas/')).slice(0,10)
})"""
r2 = puente.enviar("eval", script=script)
print(r2.get("data") if r2.get("ok") else r2.get("error"))
