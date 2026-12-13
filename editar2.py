# -*- coding: utf-8 -*-
"""Abre la pestaña Descripción del editor y lee el texto actual."""
import puente

print("click Descripción:", puente.enviar("click", texto="Descripción").get("ok"))
puente.enviar("wait", ms=2500)

script = """JSON.stringify({
  url: location.href,
  tieneEditor: !!document.querySelector('.tiptap'),
  texto: (document.querySelector('.tiptap')||{}).innerText || null,
  botones: [...document.querySelectorAll('button')]
     .map(e => (e.textContent||'').trim()).filter(Boolean).slice(0,15)
})"""
r = puente.enviar("eval", script=script)
print(r.get("data") if r.get("ok") else r.get("error"))
