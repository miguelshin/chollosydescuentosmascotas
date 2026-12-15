# -*- coding: utf-8 -*-
"""Paso 2c: seleccionar el repo del menú y cerrar."""
import json

import puente

d = puente.enviar("eval", script="""() => {
    const todos = [...document.querySelectorAll('*')]
        .filter(e => e.children.length === 0 &&
                (e.textContent||'').trim() === 'miguelshin/chollosydescuentosmascotas');
    if (!todos.length) return {click: false};
    const el = todos[todos.length - 1];
    let clickable = el;
    for (let i = 0; i < 4 && clickable.parentElement; i++) {
        const rol = clickable.getAttribute('role');
        if (clickable.tagName === 'BUTTON' || clickable.tagName === 'A' ||
            rol === 'option' || rol === 'menuitem' || clickable.tagName === 'LABEL') break;
        clickable = clickable.parentElement;
    }
    clickable.click();
    return {click: true, tag: clickable.tagName, rol: clickable.getAttribute('role')};
}""", espera=120)
print("click:", json.dumps(d.get("data"), ensure_ascii=False)[:400])
puente.enviar("wait", ms=2000, espera=60)

info = puente.enviar("eval", script="""() => {
    const m = document.body.innerText.match(/Repositories\\s*\\d+\\s*\\(\\d+\\)/);
    return {texto: m ? m[0] : null,
            hay_filtro: !!document.querySelector('#repository-menu-list-filter'),
            cuerpo: document.body.innerText.slice(0, 300)};
}""", espera=120)
print(json.dumps(info.get("data"), ensure_ascii=False, indent=1)[:900])
