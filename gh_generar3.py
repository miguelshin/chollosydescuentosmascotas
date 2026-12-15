# -*- coding: utf-8 -*-
"""Confirmar el diálogo y leer el token generado."""
import json

import puente

r = puente.enviar("eval", script="""() => {
    const diags = [...document.querySelectorAll('dialog-helper, [role=dialog]')]
        .filter(e => e.open || e.offsetParent !== null);
    for (const dl of diags) {
        const b = [...dl.querySelectorAll('button')]
            .find(e => /^generate token$/i.test((e.textContent || '').trim()) && e.offsetParent !== null);
        if (b) { b.click(); return {click: true}; }
    }
    const bs = [...document.querySelectorAll('button')]
        .filter(e => e.offsetParent !== null && /^generate token$/i.test((e.textContent || '').trim()));
    if (bs.length) { bs[bs.length - 1].click(); return {click: true, via: 'global'}; }
    return {click: false};
}""", espera=120)
print("confirmar:", r.get("data"))
puente.enviar("wait", ms=6000, espera=60)

d = puente.enviar("eval", script="""() => {
    const t = document.body.innerText;
    const m = t.match(/github_pat_[A-Za-z0-9_]+/);
    const inputs = [...document.querySelectorAll('input, code, pre')]
        .map(e => e.value || e.textContent || '')
        .filter(v => /github_pat_/.test(v)).slice(0, 2);
    return {url: location.href, token: m ? m[0] : null, inputs,
            titulo: document.title, extracto: t.slice(0, 300).replace(/\\n+/g, ' | ')};
}""", espera=120)
print(json.dumps(d.get("data"), ensure_ascii=False, indent=1)[:1200])
