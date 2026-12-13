# -*- coding: utf-8 -*-
"""Inspecciona la página de edición del cupón."""
import puente

URL = "https://www.chollometro.com/cupones/50-en-la-2a-unidad-en-salvaje-tiendanimal-2114178/edit"

r = puente.enviar("goto", url=URL)
print("goto:", r.get("ok"), r.get("data") or r.get("error"))
puente.enviar("wait", ms=3500)

script = """JSON.stringify({
  url: location.href,
  tiptap: !!document.querySelector('.tiptap'),
  campos: [...document.querySelectorAll('input,textarea,[contenteditable="true"]')]
     .map(e => ({tag:e.tagName, ph:e.getAttribute('placeholder'), id:e.id||null})),
  botones: [...document.querySelectorAll('button')]
     .map(e => (e.textContent||'').trim()).filter(Boolean).slice(0,20)
})"""
r2 = puente.enviar("eval", script=script)
print(r2.get("data") if r2.get("ok") else r2.get("error"))
