# -*- coding: utf-8 -*-
"""Ejecución de prueba del cronjob desde la edición y lectura del resultado."""
import json

import puente

puente.enviar("html_url", url="https://console.cron-job.org/jobs/9085712",
              espera_ms=6000, espera=180)
puente.enviar("wait", ms=1500, espera=60)
puente.enviar("click", texto="Avanzado", exacto=True, espera=120)
puente.enviar("wait", ms=1200, espera=60)

r = puente.enviar("click", texto="Ejecución de prueba", espera=120)
print("click prueba:", r.get("ok"), r.get("error"))
puente.enviar("wait", ms=1800, espera=60)

# confirmar en el diálogo
d = puente.enviar("eval", script="""() => {
    const dl = [...document.querySelectorAll('[role=dialog], .MuiDialog-root')]
        .filter(e => e.offsetParent !== null);
    const txt = dl.map(e => (e.innerText || '').replace(/\\s+/g, ' ').slice(0, 200));
    const b = [...document.querySelectorAll('button')]
        .find(e => /^iniciar ejecución de prueba$/i.test((e.textContent || '').trim()));
    if (b) b.click();
    return {dialogos: txt, click: !!b};
}""", espera=120)
print("dialogo:", json.dumps(d.get("data"), ensure_ascii=False)[:500])
puente.enviar("wait", ms=6000, espera=90)

res = puente.enviar("eval", script="""() => {
    const dl = [...document.querySelectorAll('[role=dialog], .MuiDialog-root')]
        .filter(e => e.offsetParent !== null);
    return (dl.length ? dl[0].innerText : document.body.innerText).replace(/\\n+/g, ' | ').slice(0, 1800);
}""", espera=120)
print("resultado:", (res.get("data") or "")[:1800])
