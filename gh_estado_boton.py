# -*- coding: utf-8 -*-
"""¿Hay algún diálogo abierto o el botón Generate deshabilitado?"""
import json

import puente

d = puente.enviar("eval", script="""() => {
    const diags = [...document.querySelectorAll('[role=dialog], dialog-helper')]
        .filter(e => e.offsetParent !== null || (e.tagName === 'DIALOG-HELPER' && e.open))
        .map(e => ({tag: e.tagName, txt: (e.innerText || '').trim().slice(0, 120)}));
    const subs = [...document.querySelectorAll('button[type=submit]')]
        .map(b => ({txt: (b.textContent || '').trim(), visible: b.offsetParent !== null,
                    disabled: b.disabled, rect: b.getBoundingClientRect().top,
                    form: b.form ? b.form.id || b.form.getAttribute('action') : null}));
    const gp = [...document.querySelectorAll('button, input[type=submit]')]
        .filter(b => /generate token/i.test(b.textContent || b.value || ''))
        .map(b => ({tag: b.tagName, type: b.type, visible: b.offsetParent !== null,
                    disabled: b.disabled, txt: (b.textContent || b.value || '').trim()}));
    return {diags, subs, gp};
}""", espera=120)
print(json.dumps(d.get("data"), ensure_ascii=False, indent=1)[:2000])
