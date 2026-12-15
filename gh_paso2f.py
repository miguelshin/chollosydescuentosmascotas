# -*- coding: utf-8 -*-
"""Paso 2f: clicar el elemento del repo y comprobar que queda seleccionado."""
import json

import puente

d = puente.enviar("eval", script="""() => {
    const dl = document.querySelector('#repository-menu-list-dialog') ||
               document.querySelector('[role=dialog]') || document;
    const items = [...dl.querySelectorAll('li, [role=option], button, label, .ActionListItem')]
        .filter(e => /chollosydescuentosmascotas/.test(e.textContent || ''));
    if (!items.length) return {click: false};
    const el = items[items.length - 1];
    el.click();
    return {click: true, tag: el.tagName, cls: (el.className || '').slice(0, 60)};
}""", espera=120)
print("click:", json.dumps(d.get("data"), ensure_ascii=False))
puente.enviar("wait", ms=2000, espera=60)

info = puente.enviar("eval", script="""() => {
    const m = document.body.innerText.match(/Repositories\\s*\\d+\\s*\\(\\d+\\)/);
    const sel = [...document.querySelectorAll('input[name="repository_ids[]"]')]
        .map(e => ({val: e.value, checked: e.checked}));
    const dialogo = !!document.querySelector('#repository-menu-list-dialog');
    return {texto: m ? m[0].replace(/\\s+/g, ' ') : null, sel, dialogo};
}""", espera=120)
print(json.dumps(info.get("data"), ensure_ascii=False, indent=1)[:800])
