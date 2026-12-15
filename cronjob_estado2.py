# -*- coding: utf-8 -*-
"""Estado actual del cronjob en cron-job.org (fila de la lista)."""
import json

import puente

puente.enviar("html_url", url="https://console.cron-job.org/jobs",
              espera_ms=6000, espera=180)
puente.enviar("wait", ms=1500, espera=60)

d = puente.enviar("eval", script="""() => {
    const t = document.body.innerText.replace(/\\n+/g, ' | ');
    const filas = [...document.querySelectorAll('tr')].map(tr => (tr.innerText || '').replace(/\\s+/g, ' ').trim()).filter(Boolean);
    return {filas: filas.slice(0, 4),
            links: [...document.querySelectorAll('a[href*="/jobs/"]')].map(a => a.getAttribute('href')).slice(0, 6)};
}""", espera=120)
print(json.dumps(d.get("data"), ensure_ascii=False, indent=1)[:1200])

# historial
puente.enviar("html_url", url="https://console.cron-job.org/jobs/9085712/history",
              espera_ms=6000, espera=180)
puente.enviar("wait", ms=1500, espera=60)
h = puente.enviar("eval", script="""() => {
    const t = document.body.innerText.replace(/\\n+/g, ' | ');
    const i = t.indexOf('Ejecutado');
    return t.slice(i >= 0 ? i : 0, i + 600);
}""", espera=120)
print(h.get("data"))
