# -*- coding: utf-8 -*-
"""Lista los botones disponibles para guardar la edición."""
import puente

r = puente.enviar("eval", script="JSON.stringify([...document.querySelectorAll('button')].map(e=>({t:(e.textContent||'').trim(), v:e.offsetParent!==null})).filter(o=>o.t))")
print(r.get("data"))
