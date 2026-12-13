# -*- coding: utf-8 -*-
"""Encuentra el enlace al perfil / mis ofertas estando logueado."""
import puente

puente.enviar("goto", url="https://www.chollometro.com/")

script = """JSON.stringify(
  [...document.querySelectorAll('a')]
    .map(a => ({t: (a.textContent||'').trim().slice(0,40), h: a.getAttribute('href')}))
    .filter(o => o.h && /user|perfil|mis|cuenta|buzon|buzón/i.test(o.h))
    .slice(0, 20)
)"""
r = puente.enviar("eval", script=script)
print(r.get("data") if r.get("ok") else r.get("error"))
