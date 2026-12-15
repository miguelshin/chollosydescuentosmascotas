# -*- coding: utf-8 -*-
"""Paso final: pulsar el 'Generate token' visible y leer el token."""
import json

import puente

r = puente.enviar("eval", script="""() => {
    const bs = [...document.querySelectorAll('button[type=submit]')]
        .filter(b => b.offsetParent !== null);
    if (!bs.length) return {click: false};
    const b = bs[bs.length - 1];
    b.click();
    return {click: true, texto: (b.textContent || '').trim()};
}""", espera=120)
print("click submit visible:", r.get("data"))
puente.enviar("wait", ms=5000, espera=60)

d = puente.enviar("eval", script="""() => {
    const t = document.body.innerText;
    const m = t.match(/github_pat_[A-Za-z0-9_]+/);
    return {url: location.href, token: m ? m[0] : null, titulo: document.title,
            botones: [...document.querySelectorAll('button')]
                .map(b => (b.textContent || '').trim()).filter(Boolean).slice(0, 8),
            extracto: t.slice(0, 400).replace(/\\n+/g, ' | ')};
}""", espera=120)
print(json.dumps(d.get("data"), ensure_ascii=False, indent=1)[:1200])
