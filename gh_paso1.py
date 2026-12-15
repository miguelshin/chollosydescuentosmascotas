# -*- coding: utf-8 -*-
"""Paso 1: nombre del token y 'Only select repositories'."""
import json

import puente

r = puente.enviar("fill", selector="#user_programmatic_access_name",
                  valor="cron-tech", delay=30, espera=120)
print("nombre:", r.get("ok"), r.get("error"))

d = puente.enviar("eval", script="""() => {
    const radio = document.querySelector('#install_target_selected');
    if (radio && !radio.checked) radio.click();
    return {checked: radio ? radio.checked : null};
}""", espera=120)
print("radio seleccionado:", d.get("data"))
puente.enviar("wait", ms=2500, espera=60)

info = puente.enviar("eval", script="""() => {
    const textos = [...document.querySelectorAll('label,h3,legend,button,span')]
        .map(e => (e.textContent||'').trim())
        .filter(t => t && t.length < 60 &&
                /repositor|select|miguel|permission|actions/i.test(t));
    const inputs = [...document.querySelectorAll('input')]
        .filter(e => e.type !== 'hidden')
        .map(e => ({type: e.type, id: e.id, name: e.name, ph: e.placeholder || null,
                    aria: e.getAttribute('aria-label'), checked: e.checked,
                    valor: (e.type === 'text' || e.type === 'search') ? e.value : null}));
    return {textos: [...new Set(textos)].slice(0, 30), inputs};
}""", espera=120)
print(json.dumps(info.get("data"), ensure_ascii=False, indent=1)[:2500])
