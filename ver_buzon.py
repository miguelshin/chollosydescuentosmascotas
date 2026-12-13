# -*- coding: utf-8 -*-
"""Lista enlaces del buzón tras navegar."""
import puente

puente.enviar("wait", ms=2500)

script = """JSON.stringify({
  url: location.href,
  enlaces: [...document.querySelectorAll('a')]
    .map(a => ({t: (a.textContent || '').trim().slice(0, 65),
                h: a.getAttribute('href')}))
    .filter(o => o.h && o.h.includes('/ofertas/'))
    .slice(0, 12)
})"""
r = puente.enviar("eval", script=script)
print(r.get("data") if r.get("ok") else r.get("error"))
