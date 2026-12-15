# -*- coding: utf-8 -*-
"""Paso 2: abrir selector de repositorios, filtrar y elegir el repo."""
import json

import puente

d = puente.enviar("eval", script="""() => {
    const b = [...document.querySelectorAll('button')]
        .find(e => /select repositories/i.test(e.textContent||''));
    if (b) b.click();
    return b ? (b.textContent||'').trim() : null;
}""", espera=120)
print("boton:", d.get("data"))
puente.enviar("wait", ms=2000, espera=60)

# escribir filtro
f = puente.enviar("fill", selector="#repository-menu-list-filter",
                  valor="chollosydescuentos", delay=35, espera=120)
print("filtro:", f.get("ok"), f.get("error"))
puente.enviar("wait", ms=2500, espera=60)

info = puente.enviar("eval", script="""() => {
    const items = [...document.querySelectorAll('[role=option], [role=menuitem], li, button, label')]
        .map(e => (e.textContent||'').trim())
        .filter(t => /chollos|miguelshin/i.test(t) && t.length < 80);
    const filtro = document.querySelector('#repository-menu-list-filter');
    return {filtro: filtro ? filtro.value : null, items: [...new Set(items)].slice(0, 12)};
}""", espera=120)
print(json.dumps(info.get("data"), ensure_ascii=False, indent=1)[:1500])
