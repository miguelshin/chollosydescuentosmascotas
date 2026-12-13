# -*- coding: utf-8 -*-
"""Localiza la oferta del cupón en el perfil del usuario."""
import json

import puente

r = puente.enviar("goto", url="https://www.chollometro.com/user/chollos_mascotas")
print("goto:", r.get("ok"))

script = """JSON.stringify({
  url: location.href,
  h1: (document.querySelector('h1') || {}).textContent,
  ofertas: [...document.querySelectorAll('a[href*="/ofertas/"]')]
      .slice(0, 10)
      .map(a => ({t: a.textContent.trim().slice(0, 70),
                  h: a.getAttribute('href')}))
})"""
r2 = puente.enviar("eval", script=script)
print(r2.get("data") if r2.get("ok") else r2.get("error"))
