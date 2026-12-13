# -*- coding: utf-8 -*-
"""Abre el editor de la oferta y muestra el formulario."""
import puente

print("click Editar:", puente.enviar("click", texto="Editar").get("ok"))
puente.enviar("wait", ms=3000)

script = """JSON.stringify({
  url: location.href,
  campos: [...document.querySelectorAll('input,textarea,[contenteditable="true"]')]
     .map((e,i) => ({i, tag:e.tagName, ph:e.getAttribute('placeholder'),
                     id:e.id||null,
                     texto:(e.innerText||'').slice(0,80)})),
  botones: [...document.querySelectorAll('button')]
     .map(e => (e.textContent||'').trim()).filter(Boolean).slice(0,20)
})"""
r = puente.enviar("eval", script=script)
print(r.get("data") if r.get("ok") else r.get("error"))
