# -*- coding: utf-8 -*-
"""Opciones del menú 'Add permissions'."""
import json

import puente

d = puente.enviar("eval", script="""() => {
    const dls = [...document.querySelectorAll('[role=dialog], dialog-helper, .Overlay')];
    const out = [];
    for (const dl of dls) {
        const t = (dl.innerText || '').trim().replace(/\\s+/g, ' ');
        if (t) out.push(t.slice(0, 300));
    }
    const opts = [...document.querySelectorAll('button[role=option], [role=menuitem], [role=menuitemcheckbox], .ActionListContent')]
        .map(e => ({t: (e.textContent || '').trim().replace(/\\s+/g, ' ').slice(0, 60),
                    val: e.getAttribute('data-value')})).filter(x => x.t).slice(0, 15);
    return {dialogos: out, opts};
}""", espera=120)
print(json.dumps(d.get("data"), ensure_ascii=False, indent=1)[:2000])
