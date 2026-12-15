# -*- coding: utf-8 -*-
"""Estructura de los items del diálogo de repositorios."""
import json

import puente

d = puente.enviar("eval", script="""() => {
    const dl = document.querySelector('#repository-menu-list-dialog');
    if (!dl) return {error: 'sin dialogo'};
    const items = [...dl.querySelectorAll('li, button, a, label, [role=option]')];
    const out = items.map(e => ({
        tag: e.tagName, role: e.getAttribute('role'),
        cls: (e.className || '').toString().slice(0, 90),
        texto: (e.textContent || '').trim().replace(/\\s+/g, ' ').slice(0, 60),
        data: Object.fromEntries([...e.attributes].filter(a => a.name.startsWith('data-'))
                                 .map(a => [a.name, a.value.slice(0, 40)]))
    })).filter(x => x.texto);
    return {n: items.length, out: out.slice(0, 10), html_dialogo: dl.innerHTML.slice(0, 600)};
}""", espera=120)
print(json.dumps(d.get("data"), ensure_ascii=False, indent=1)[:2500])
