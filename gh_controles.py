# -*- coding: utf-8 -*-
"""Detalle de controles del formulario de token de GitHub."""
import json

import puente

d = puente.enviar("eval", script="""() => {
    const botones = [...document.querySelectorAll('button')]
        .map(b => ({t: (b.textContent||'').trim().slice(0, 45), type: b.type,
                    disabled: b.disabled, id: b.id})).filter(b => b.t);
    const selects = [...document.querySelectorAll('select')]
        .map(s => ({name: s.name, id: s.id, aria: s.getAttribute('aria-label'),
                    opciones: [...s.options].map(o => o.textContent.trim()).slice(0, 6)}));
    const owner = [...document.querySelectorAll('button, summary, [role=button]')]
        .map(e => (e.textContent||'').trim()).filter(t => /miguel|Select resource|resource owner/i.test(t)).slice(0, 8);
    const perms = [...document.querySelectorAll('h3, summary, span')]
        .map(e => (e.textContent||'').trim()).filter(t => /repository permissions|account permissions/i.test(t)).slice(0, 6);
    return {botones, selects, owner, perms,
            visible_repo_access: document.querySelector('#install_target_selected')?.outerHTML.slice(0,200)};
}""", espera=120)
print(json.dumps(d.get("data"), ensure_ascii=False, indent=1)[:3500])
