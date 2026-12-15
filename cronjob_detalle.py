# -*- coding: utf-8 -*-
"""Detalle de la ejecución de las 12:40 del cronjob."""
import json

import puente

puente.enviar("html_url", url="https://console.cron-job.org/jobs/9085712/history",
              espera_ms=6000, espera=180)
puente.enviar("wait", ms=1500, espera=60)

links = puente.enviar("eval", script="""() => [...document.querySelectorAll('a, button')]
    .filter(e => /detalle|detail/i.test((e.textContent || '').trim()))
    .map(e => ({tag: e.tagName, txt: (e.textContent||'').trim(), href: e.getAttribute('href')}))""",
                     espera=120)
print("botones detalle:", json.dumps(links.get("data"), ensure_ascii=False)[:600])

# pulsar el primer DETALLES
r = puente.enviar("click", texto="Detalles", exacta=False) if False else None
r = puente.enviar("eval", script="""() => {
    const b = [...document.querySelectorAll('a, button')]
        .find(e => /^detalles$/i.test((e.textContent || '').trim()));
    if (!b) return false;
    b.click();
    return true;
}""", espera=120)
print("click detalles:", r.get("data"))
puente.enviar("wait", ms=2500, espera=60)

d = puente.enviar("eval", script="""() => {
    const t = document.body.innerText.replace(/\\n+/g, ' | ');
    const i = t.search(/solicitud|request|respuesta|response|encabezado/i);
    return {url: location.href, texto: t.slice(i >= 0 ? i : 0, (i >= 0 ? i : 0) + 1800)};
}""", espera=120)
print((d.get("data") or {}).get("texto", "")[:1800])
