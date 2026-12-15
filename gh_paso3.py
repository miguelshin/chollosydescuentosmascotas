# -*- coding: utf-8 -*-
"""Paso 3: cerrar diálogo y ver la sección de permisos."""
import json

import puente

r = puente.enviar("click", selector='button[data-close-dialog-id="repository-menu-list-dialog"]',
                  espera=60)
print("cerrar:", r.get("ok"), r.get("error"))
puente.enviar("wait", ms=1500, espera=60)

# desplegar 'Add permissions' si hace falta
d = puente.enviar("eval", script="""() => {
    const b = [...document.querySelectorAll('button')]
        .find(e => /add permissions/i.test(e.textContent || ''));
    if (b) b.click();
    return !!b;
}""", espera=120)
print("add permissions click:", d.get("data"))
puente.enviar("wait", ms=1500, espera=60)

info = puente.enviar("eval", script="""() => {
    const cuerpo = document.body.innerText;
    const i = cuerpo.indexOf('Permissions');
    const j = cuerpo.indexOf('Account0');
    const menu = [...document.querySelectorAll('[role=menuitem], [role=menuitemcheckbox], button')]
        .map(e => (e.textContent || '').trim().replace(/\\s+/g, ' '))
        .filter(t => /permission|repository|account/i.test(t)).slice(0, 20);
    return {zona: i >= 0 ? cuerpo.slice(i, i + 500).replace(/\\n+/g, ' | ') : null, menu};
}""", espera=120)
print(json.dumps(info.get("data"), ensure_ascii=False, indent=1)[:2200])
