# -*- coding: utf-8 -*-
"""Pulsar el botón visible 'Generate token' (type=button) y ver el diálogo."""
import json

import puente

r = puente.enviar("eval", script="""() => {
    const b = [...document.querySelectorAll('button')]
        .find(e => e.type === 'button' && e.offsetParent !== null &&
                   /generate token/i.test(e.textContent || ''));
    if (!b) return {click: false};
    b.click();
    return {click: true};
}""", espera=120)
print("click:", r.get("data"))
puente.enviar("wait", ms=3000, espera=60)

d = puente.enviar("eval", script="""() => {
    const t = document.body.innerText;
    const m = t.match(/github_pat_[A-Za-z0-9_]+/);
    const diags = [...document.querySelectorAll('[role=dialog], dialog-helper')]
        .filter(e => e.open || e.offsetParent !== null)
        .map(e => (e.innerText || '').trim().replace(/\\s+/g, ' ').slice(0, 300));
    const botones = [...document.querySelectorAll('button')]
        .filter(b => b.offsetParent !== null)
        .map(b => (b.textContent || '').trim()).filter(Boolean).slice(-10);
    return {url: location.href, token: m ? m[0] : null, diags, botones,
            extracto: t.slice(-500).replace(/\\n+/g, ' | ')};
}""", espera=120)
print(json.dumps(d.get("data"), ensure_ascii=False, indent=1)[:2000])
