# -*- coding: utf-8 -*-
"""Estado tras el click: diálogo, sección de repos y campos ocultos."""
import json

import puente

d = puente.enviar("eval", script="""() => {
    const dialogo = document.querySelector('#repository-menu-list-dialog');
    const cuerpo = document.body.innerText;
    const i = cuerpo.indexOf('Repository access');
    return {
        dialogo_abierto: !!dialogo,
        seccion: i >= 0 ? cuerpo.slice(i, i + 260).replace(/\\n+/g, ' | ') : null,
        ids: [...document.querySelectorAll('input[name="repository_ids[]"]')]
            .map(e => ({val: e.value, checked: e.checked, cls: e.className.slice(0, 40)})),
        boton: (document.querySelector('#repository-menu-list-button')?.innerText || '').replace(/\\s+/g, ' ')
    };
}""", espera=120)
print(json.dumps(d.get("data"), ensure_ascii=False, indent=1)[:1500])
