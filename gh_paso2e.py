# -*- coding: utf-8 -*-
"""HTML del diálogo de repositorios (recortado alrededor del repo)."""
import puente

d = puente.enviar("eval", script="""() => {
    const dl = document.querySelector('#repository-menu-list-dialog') ||
               document.querySelector('dialog-helper dialog') ||
               document.querySelector('[role=dialog]');
    if (!dl) return {html: null};
    const html = dl.innerHTML;
    const i = html.indexOf('chollosydescuentos');
    return {html: i >= 0 ? html.slice(Math.max(0, i - 400), i + 300) : html.slice(0, 1200)};
}""", espera=120)
print((d.get("data") or {}).get("html"))
