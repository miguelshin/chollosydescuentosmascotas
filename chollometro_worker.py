# -*- coding: utf-8 -*-
"""
Worker: abre Chrome visible y ejecuta órdenes que se escriben en
data/cdp_cmd.json, dejando el resultado en data/cdp_result.json.

Órdenes soportadas (campo "action"):
  state                       -> url, título, si hay sesión
  goto        {url}
  click       {selector} | {texto}
  fill        {selector, valor}
  eval        {script}
  screenshot  {ruta}
  wait        {ms}

Uso: python chollometro_worker.py   (dejar en segundo plano)
"""
import json
import re
import time
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = Path(__file__).parent
PERFIL = BASE / "data" / "perfil_chrome_cdp"
CMD = BASE / "data" / "cdp_cmd.json"
RES = BASE / "data" / "cdp_result.json"
PERFIL.mkdir(parents=True, exist_ok=True)

ultimo = 0
# al arrancar, no re-ejecutar la última orden que quedó en el fichero
# (podría ser un flujo_auto con publicar=True ya procesado antes de reiniciar)
if CMD.exists():
    try:
        ultimo = int(json.loads(CMD.read_text(encoding="utf-8")).get("id", 0))
    except Exception:
        pass

MESES_ES = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
            "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
            "octubre": 10, "noviembre": 11, "diciembre": 12}


def _dias_desde_texto(txt):
    """'16 de noviembre' o 'hace 3 sem' -> días transcurridos."""
    t = (txt or "").lower()
    m = re.search(r"hace\s+(\d+)\s*(minuto|hora|d[ií]a|semana|mes|año)", t)
    if m:
        n, u = int(m.group(1)), m.group(2)
        if "min" in u or "hora" in u:
            return 0
        if "dia" in u or "día" in u:
            return n
        if "sem" in u:
            return n * 7
        if "mes" in u:
            return n * 30
        return n * 365
    m = re.search(r"(\d{1,2})\s+de\s+([a-záéíóú]+)", t)
    if m and m.group(2) in MESES_ES:
        ahora = datetime.now()
        try:
            f = datetime(ahora.year, MESES_ES[m.group(2)], int(m.group(1)))
            if f > ahora:
                f = datetime(ahora.year - 1, MESES_ES[m.group(2)], int(m.group(1)))
            return (ahora - f).days
        except ValueError:
            return None
    return None


def responder(payload):
    RES.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")


with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=str(PERFIL), headless=False, channel="chrome",
        viewport=None,
        args=["--disable-blink-features=AutomationControlled",
              "--start-maximized"])
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    try:
        page.goto("https://www.chollometro.com/", wait_until="domcontentloaded")
    except Exception:
        pass
    print("worker listo")
    responder({"ok": True, "data": "worker iniciado"})

    while True:
        time.sleep(1.5)
        # recuperar la pestaña si se ha cerrado (o salir para que el
        # supervisor reinicie el worker si se cerró el navegador entero)
        try:
            if page.is_closed():
                page = ctx.new_page()
                try:
                    page.goto("https://www.chollometro.com/",
                              wait_until="domcontentloaded")
                except Exception:
                    pass
        except Exception:
            raise SystemExit(1)
        if not CMD.exists():
            continue
        try:
            orden = json.loads(CMD.read_text(encoding="utf-8"))
        except Exception:
            continue
        oid = orden.get("id", 0)
        if oid <= ultimo:
            continue
        ultimo = oid
        accion = orden.get("action")
        try:
            if accion == "flujo_cupon":
                c = orden["candidato"]
                page.goto("https://www.chollometro.com/", wait_until="domcontentloaded")
                page.wait_for_timeout(1800)
                page.get_by_text("Comparte", exact=True).first.click(timeout=8000)
                page.wait_for_timeout(2200)
                page.get_by_text("Código promocional", exact=True).first.click(timeout=8000)
                page.wait_for_timeout(2200)
                page.locator("#link").first.click(timeout=6000)
                page.locator("#link").first.type(c["url"], delay=18)
                page.wait_for_timeout(600)
                if c.get("codigo"):
                    page.locator("#voucherCode").first.type(c["codigo"], delay=40)
                page.get_by_role("button", name="¡Empecemos!").first.click(timeout=8000)
                page.wait_for_timeout(5000)

                # tipo de descuento (+ porcentaje solo si aplica)
                if c.get("tipo") == "otro":
                    page.evaluate("""() => {
                        const l=[...document.querySelectorAll('label')]
                            .find(e=>e.textContent.trim()==='Otro');
                        if(l) l.click();
                    }""")
                    page.wait_for_timeout(700)
                else:
                    page.evaluate("""() => {
                        const l=[...document.querySelectorAll('label')]
                            .find(e=>e.textContent.includes('Descuento (%)'));
                        if(l) l.click();
                    }""")
                    page.wait_for_timeout(800)
                    pct = page.get_by_placeholder("0.00").first
                    pct.click(); pct.fill(""); page.wait_for_timeout(200)
                    pct.type(str(c.get("pct", 20)), delay=90)
                    page.wait_for_timeout(600)
                page.evaluate("""() => {
                    const b=[...document.querySelectorAll('button,label,span,div')]
                        .filter(e=>e.textContent.trim()==='Online');
                    if(b.length) b[b.length-1].click();
                }""")

                t = page.get_by_placeholder("Descripción breve del Código Promocional").first
                t.click(); t.fill(""); page.wait_for_timeout(200)
                t.type(c["titulo"], delay=22)
                page.wait_for_timeout(800)

                page.get_by_role("button", name="Siguiente").first.click(timeout=6000)
                page.wait_for_timeout(2200)      # galería
                page.get_by_role("button", name="Siguiente").first.click(timeout=6000)
                page.wait_for_timeout(2200)      # descripción
                page.locator(".tiptap").first.click(timeout=6000)
                page.locator(".tiptap").first.fill(c["descripcion"])
                page.wait_for_timeout(1200)
                page.get_by_role("button", name="Siguiente").first.click(timeout=6000)
                page.wait_for_timeout(2200)      # detalles
                page.get_by_text("Revisar info", exact=True).first.click(timeout=6000)
                page.wait_for_timeout(2500)

                if orden.get("publicar"):
                    page.evaluate("""() => {
                        const b=[...document.querySelectorAll('button')]
                            .filter(e=>e.textContent.trim().toLowerCase().includes('compartir c'));
                        if(b.length) b[b.length-1].click();
                    }""")
                    page.wait_for_timeout(5000)
                    data = {"estado": "enviado", "url": page.url,
                            "texto": page.inner_text("body")[:300]}
                else:
                    data = {"estado": "en_revision", "url": page.url}
            elif accion == "form_cupon":
                page.goto("https://www.chollometro.com/", wait_until="domcontentloaded")
                page.wait_for_timeout(2000)
                page.get_by_text("Comparte", exact=True).first.click(timeout=8000)
                page.wait_for_timeout(2500)
                page.get_by_text("Código promocional", exact=True).first.click(timeout=8000)
                page.wait_for_timeout(3000)
                page.screenshot(path=str(BASE / "data" / "form_cupon.png"), full_page=True)
                data = page.evaluate("""() => ({
                    url: location.href,
                    campos: [...document.querySelectorAll('input,textarea,[contenteditable="true"],select')]
                        .map((e,i)=>({i, tag:e.tagName, id:e.id||null,
                                      ph:e.getAttribute('placeholder'),
                                      aria:e.getAttribute('aria-label')})),
                    botones: [...document.querySelectorAll('button')]
                        .map(e=>e.textContent.trim()).filter(Boolean).slice(0,25),
                    textos: [...document.querySelectorAll('label,h1,h2,h3,legend')]
                        .map(e=>e.textContent.trim()).filter(Boolean).slice(0,30)
                })""")
            elif accion == "html_url":
                page.goto(orden["url"], wait_until="domcontentloaded", timeout=45000)
                page.wait_for_timeout(int(orden.get("espera_ms") or 3000))
                if orden.get("scroll"):
                    for _ in range(3):
                        page.mouse.wheel(0, 1400)
                        page.wait_for_timeout(500)
                data = {"url": page.url, "html": page.content()[:3000000]}
            elif accion in ("ofertas_chollo", "tarjetas_chollo"):
                from urllib.parse import quote_plus
                page.goto(f"https://www.chollometro.com/search?q={quote_plus(orden['q'])}",
                          wait_until="domcontentloaded")
                page.wait_for_timeout(3000)
                data = page.evaluate("""() => [...document.querySelectorAll('.threadListCard')]
                    .map(c => {
                        const q = s => c.querySelector(s);
                        const txt = e => e ? (e.textContent || '').replace(/\\s+/g, ' ').trim() : null;
                        const a = q('a.thread-title');
                        const precio = q('.thread-price')
                            || [...c.querySelectorAll('span[class*="text--b"]')]
                                 .find(e => e.textContent.includes('€'));
                        const tachado = q('.text--lineThrough');
                        const badge = q('.textBadge');
                        const tienda = q('a[data-t="merchantLink"]');
                        const temp = q('.vote-temp');
                        const chip = q('.chip span');
                        const img = q('img.thread-image');
                        const m = tachado ? txt(tachado).match(/([\\d.]+,\\d{2})/) : null;
                        return {
                            titulo: txt(a),
                            href: a ? a.getAttribute('href') : null,
                            precio_txt: txt(precio),
                            anterior_txt: m ? m[1] : null,
                            badge: txt(badge),
                            tienda: txt(tienda),
                            temperatura: txt(temp),
                            estado: txt(chip),
                            imagen: img ? img.getAttribute('src') : null,
                            texto: txt(c)
                        };
                    }).filter(o => o.titulo && o.precio_txt)""")
            elif accion == "html_cards":
                from urllib.parse import quote_plus
                page.goto(f"https://www.chollometro.com/search?q={quote_plus(orden['q'])}",
                          wait_until="domcontentloaded")
                page.wait_for_timeout(3000)
                idx = orden.get("indices") or [0, 1, 2]
                data = page.evaluate("""(idx) => {
                    const cs = [...document.querySelectorAll('.threadListCard')];
                    return idx.map(i => cs[i] ? cs[i].outerHTML : null);
                }""", idx)
            elif accion == "diag_chollo":
                from urllib.parse import quote_plus
                page.goto(f"https://www.chollometro.com/search?q={quote_plus(orden['q'])}",
                          wait_until="domcontentloaded")
                page.wait_for_timeout(3000)
                data = page.evaluate("""() => {
                    const titulos = [...document.querySelectorAll('a.thread-title')];
                    return {
                        tarjetas: document.querySelectorAll('.threadListCard').length,
                        titulos: titulos.length,
                        detalle: titulos.map(a => {
                            const c = a.closest('[class*="threadListCard"], [class*="thread"]');
                            return {
                                titulo: (a.textContent||'').trim().slice(0,45),
                                padre: c ? c.className : null,
                                tiene_precio: !!a.parentElement.parentElement.querySelector('.thread-price')
                            };
                        })
                    };
                }""")
            elif accion == "html_chollo":
                from urllib.parse import quote_plus
                page.goto(f"https://www.chollometro.com/search?q={quote_plus(orden['q'])}",
                          wait_until="domcontentloaded")
                page.wait_for_timeout(3000)
                data = page.evaluate("""() => {
                    const as = [...document.querySelectorAll('a[href*="/ofertas/"]')];
                    const out = [];
                    for (const a of as.slice(0, 3)) {
                        let c = a;
                        for (let i = 0; i < 5 && c; i++) {
                            c = c.parentElement;
                            if (c && c.textContent.trim().length > 90) break;
                        }
                        out.push(c ? c.outerHTML : a.outerHTML);
                    }
                    return out;
                }""")
            elif accion == "comparar_chollo":
                from urllib.parse import quote_plus
                q = orden["q"]
                precio_obj = float(orden.get("precio") or 0)
                page.goto(f"https://www.chollometro.com/search?q={quote_plus(q)}",
                          wait_until="domcontentloaded")
                page.wait_for_timeout(2500)
                filas = page.evaluate("""() => [...document.querySelectorAll(
                    'a[href*="/ofertas/"]')].map(a => ({
                        t: (a.textContent || '').trim(),
                        h: a.getAttribute('href')
                    })).filter(o => o.t.length > 10)""")

                palabras = [w for w in q.lower().split() if len(w) > 3][:3]
                candidatos = [f for f in filas
                              if all(p in f["t"].lower() for p in palabras)]
                if not candidatos:
                    data = {"existe": False}
                else:
                    url = "https://www.chollometro.com" + candidatos[0]["h"]
                    page.goto(url, wait_until="domcontentloaded")
                    page.wait_for_timeout(2500)
                    datos_pag = page.evaluate("""() => {
                        const texto = document.body.innerText;
                        const importes = (texto.match(/\\d{1,3}[.,]\\d{2}\\s*€/g) || []).slice(0, 6);
                        const externo = [...document.querySelectorAll('a[href^="http"]')]
                            .map(a => a.href)
                            .filter(h => !h.includes('chollometro.com'))
                            .find(h => /kiwoko|tiendanimal|amazon\\.|zooplus|medpets/i.test(h)) || null;
                        const fecha = (texto.match(/Publicado ([^\\n]{0,40})/i) || [])[1] || null;
                        return {importes, externo, fecha};
                    }""")
                    precios = []
                    for imp in datos_pag.get("importes", []):
                        try:
                            precios.append(float(imp.replace("€", "").replace(".", "")
                                                 .replace(",", ".").strip()))
                        except Exception:
                            pass
                    precio_existente = min(precios) if precios else None

                    def limpia(u):
                        if not u:
                            return ""
                        return re.sub(r"^https?://(www\.)?", "", u.split("?")[0]).rstrip("/")

                    mismo_enlace = bool(datos_pag.get("externo")
                                        and limpia(datos_pag["externo"]) == limpia(orden.get("url")))
                    mas_barato = bool(precio_existente and precio_obj
                                      and precio_obj <= precio_existente * 0.92)
                    data = {"existe": True, "titulo": candidatos[0]["t"][:90],
                            "precio": precio_existente, "mas_barato": mas_barato,
                            "mismo_enlace": mismo_enlace,
                            "enlace": datos_pag.get("externo"),
                            "fecha": datos_pag.get("fecha"),
                            "url": url}
            elif accion == "buscar_chollo":
                from urllib.parse import quote_plus
                url = f"https://www.chollometro.com/search?q={quote_plus(orden['q'])}"
                page.goto(url, wait_until="domcontentloaded")
                page.wait_for_timeout(3000)
                data = page.evaluate("""() => [...document.querySelectorAll('a[href*="/ofertas/"]')]
                    .map(a => ({t:(a.textContent||'').trim().slice(0,90),
                                h:a.getAttribute('href')}))
                    .filter(o => o.t.length > 10)""")
            elif accion == "flujo_auto":
                resumen = []
                for cand in orden["candidatos"]:
                    try:
                        # 1) duplicados: mismo producto + precio parecido + reciente
                        from urllib.parse import quote_plus
                        q = " ".join(cand["titulo"].split()[:4])
                        page.goto(f"https://www.chollometro.com/search?q={quote_plus(q)}",
                                  wait_until="domcontentloaded")
                        page.wait_for_timeout(2500)
                        tarjetas = page.evaluate("""() => [...document.querySelectorAll(
                            'a[href*="/ofertas/"]')].map(a => {
                                let c = a;
                                for (let i = 0; i < 4 && c; i++) {
                                    c = c.parentElement;
                                    if (c && c.textContent.trim().length > 80) break;
                                }
                                return (c ? c.textContent : '').replace(/\\s+/g, ' ');
                            })""")

                        palabras = [w for w in cand["titulo"].lower().split() if len(w) > 3][:3]
                        try:
                            precio_obj = float(cand["actual"].replace(",", "."))
                        except Exception:
                            precio_obj = 0

                        def _reciente(texto):
                            t = texto.lower()
                            if "terminó" not in t:
                                return True          # activa = reciente
                            m = re.search(r"terminó hace (\d+) (día|dias|días|sem|semana|mes|año)", t)
                            if m:
                                n = int(m.group(1))
                                u = m.group(2)
                                if "día" in u or "dia" in u:
                                    return n <= 60
                                if "sem" in u:
                                    return n <= 8
                                if "mes" in u:
                                    return n <= 2
                                return False
                            m = re.search(r"terminó el (\d{1,2}) ([a-záéíóú]+)", t)
                            if m:
                                meses = ("ene", "feb", "mar", "abr", "may", "jun",
                                         "jul", "ago", "sep", "oct", "nov", "dic")
                                mes = m.group(2)[:3]
                                return mes in meses[-2:]      # nov/dic de esta temporada
                            return False

                        dup = False
                        if not orden.get("dup_confirmado"):
                            for texto in tarjetas:
                                tl = texto.lower()
                                if not all(p in tl for p in palabras):
                                    continue
                                # una oferta terminada no cuenta como duplicado
                                if "terminó" in tl:
                                    continue
                                m = re.search(r"(\d+[.,]\d{2})\s*€", texto)
                                if not m:
                                    continue
                                precio_existente = float(m.group(1).replace(",", "."))
                                if precio_obj and abs(precio_existente - precio_obj) > max(0.6, precio_obj * 0.05):
                                    continue
                                dup = True
                                break

                        if dup:
                            resumen.append({"url": cand["url"], "estado": "ya_existe_mismo_precio"})
                            continue

                        page.goto("https://www.chollometro.com/", wait_until="domcontentloaded")
                        page.wait_for_timeout(1800)
                        page.get_by_text("Comparte", exact=True).first.click(timeout=8000)
                        page.wait_for_timeout(2200)
                        page.get_by_text("Oferta o promoción", exact=True).first.click(timeout=8000)
                        page.wait_for_timeout(2200)
                        page.locator("#link").first.click(timeout=6000)
                        page.locator("#link").first.type(cand["url"], delay=20)
                        page.wait_for_timeout(700)
                        page.get_by_role("button", name="¡Empecemos!").first.click(timeout=8000)
                        page.wait_for_timeout(6000)

                        # Aviso de duplicado: se aplica la regla de Chollometro.
                        #   - anterior con más de 1 mes  -> se publica la nueva
                        #   - nuestra >5% y >1 € más barata -> se publica la nueva
                        aviso = page.evaluate("""() => {
                            const t = document.body.innerText;
                            if (!/ya se ha publicado|ya esté publicado|duplicad/i.test(t))
                                return null;
                            const m = t.match(/([\\d.]+(?:,\\d{2})?)\\s*€\\s*([^\\n]{2,25}?)\\s*(?:Publicado|Actualizado)?\\s*(?:el|hace)\\s*([^\\n]{2,30})/);
                            return {
                                precio: m ? m[1] : null,
                                tienda: m ? m[2].trim() : null,
                                fecha: m ? m[3].trim() : null
                            };
                        }""")
                        if aviso:
                            previo = None
                            try:
                                previo = float(aviso["precio"].replace(".", "")
                                               .replace(",", "."))
                            except Exception:
                                previo = None
                            permitido = False
                            # más de 1 mes desde la anterior
                            dias = _dias_desde_texto(aviso.get("fecha"))
                            if dias is not None and dias > 31:
                                permitido = True
                            # o claramente más barata (>5% y >1 €)
                            if (previo and precio_obj
                                    and (previo - precio_obj) > max(1.0, previo * 0.05)):
                                permitido = True
                            if permitido:
                                try:
                                    page.get_by_text(
                                        "No, continuar con el siguiente paso"
                                    ).first.click(timeout=6000)
                                    page.wait_for_timeout(4000)
                                except Exception:
                                    resumen.append({"url": cand["url"],
                                                    "estado": "duplicada",
                                                    "precio_previo": previo,
                                                    "fecha": aviso.get("fecha")})
                                    continue
                            else:
                                resumen.append({"url": cand["url"],
                                                "estado": "duplicada",
                                                "precio_previo": previo,
                                                "fecha": aviso.get("fecha")})
                                continue

                        t = page.get_by_placeholder(
                            "Indica de qué producto o promoción se trata.").first
                        t.click()
                        t.fill("")
                        page.wait_for_timeout(300)
                        t.type(cand["titulo"], delay=25)
                        page.wait_for_timeout(900)
                        precios = page.get_by_placeholder("0.00")
                        precios.nth(0).click()
                        precios.nth(0).fill("")
                        page.wait_for_timeout(300)
                        precios.nth(0).type(cand["actual"], delay=90)
                        page.wait_for_timeout(700)
                        precios.nth(1).click()
                        precios.nth(1).fill("")
                        page.wait_for_timeout(300)
                        precios.nth(1).type(cand["habitual"], delay=90)
                        page.wait_for_timeout(1000)
                        page.evaluate("""() => {
                            const c=[...document.querySelectorAll('button,label,span,div')]
                                .filter(e=>e.textContent.trim()==='Online');
                            if(c.length) c[c.length-1].click();
                        }""")
                        page.wait_for_timeout(800)

                        page.get_by_role("button", name="Siguiente").first.click(timeout=6000)
                        page.wait_for_timeout(3500)     # galería
                        imagenes_antes = page.evaluate(
                            "() => document.querySelectorAll("
                            "'.threadSubmission-gallery--thumbnail img').length")
                        imagen_anadida = False
                        # la imagen viene en el candidato (cand["imagen"]); se
                        # admite también en la orden por compatibilidad
                        imagen_url = cand.get("imagen") or orden.get("imagen")
                        if imagen_url and not imagenes_antes:
                            try:
                                campo = page.locator('input[name="url"]').first
                                campo.click(timeout=5000)
                                campo.type(imagen_url, delay=8)
                                page.wait_for_timeout(900)
                                page.locator(
                                    'button[data-t="uploadImgViaUrl"]'
                                ).first.click(timeout=5000)
                                page.wait_for_timeout(4000)
                                imagen_anadida = page.evaluate(
                                    "() => document.querySelectorAll("
                                    "'.threadSubmission-gallery--thumbnail img')"
                                    ".length") > 0
                            except Exception:
                                imagen_anadida = False
                            # plan B: si la web no pudo descargarla por URL,
                            # la descargamos aqui y subimos el archivo
                            if not imagen_anadida:
                                try:
                                    import requests as _rq
                                    ext = ".png" if ".png" in imagen_url.lower() else ".jpg"
                                    ruta = BASE / "data" / f"img_subida_{int(time.time())}{ext}"
                                    resp = _rq.get(imagen_url, timeout=25,
                                                   headers={"User-Agent": "Mozilla/5.0"})
                                    if resp.status_code == 200 and len(resp.content) > 1500:
                                        ruta.write_bytes(resp.content)
                                        page.locator(
                                            'input[type="file"]'
                                        ).first.set_input_files(str(ruta))
                                        page.wait_for_timeout(5000)
                                        imagen_anadida = page.evaluate(
                                            "() => document.querySelectorAll("
                                            "'.threadSubmission-gallery--thumbnail img')"
                                            ".length") > 0
                                except Exception:
                                    pass
                        page.get_by_role("button", name="Siguiente").first.click(timeout=6000)
                        page.wait_for_timeout(2500)     # descripción
                        page.locator(".tiptap").first.click(timeout=6000)
                        page.locator(".tiptap").first.fill(cand["descripcion"])
                        page.wait_for_timeout(1500)
                        page.get_by_role("button", name="Siguiente").first.click(timeout=6000)
                        page.wait_for_timeout(2500)     # detalles
                        page.get_by_text("Revisar info", exact=True).first.click(timeout=6000)
                        page.wait_for_timeout(3000)

                        if orden.get("publicar"):
                            page.evaluate("""() => {
                                const b=[...document.querySelectorAll('button')]
                                    .filter(e=>e.textContent.trim().toLowerCase()
                                        .includes('compartir una oferta'));
                                if(b.length) b[b.length-1].click();
                            }""")
                            page.wait_for_timeout(6000)
                            info = page.evaluate("""() => {
                                const href = location.href;
                                const links=[...document.querySelectorAll(
                                    'a[href*="/ofertas/"]')].map(a=>a.href);
                                const texto=document.body.innerText;
                                const propia = href.includes('/ofertas/')
                                    ? href : null;
                                return {
                                    url_oferta: propia || links[0] || null,
                                    moderacion: /en moderaci[oó]n|siendo revisad|en revisi[oó]n/i.test(texto),
                                    texto: texto.slice(0, 220)
                                };
                            }""")
                            resumen.append({"url": cand["url"], "estado": "enviado",
                                            "imagenes_antes": imagenes_antes,
                                            "imagen_anadida": imagen_anadida,
                                            **info})
                            break

                        page.screenshot(path=str(BASE / "data" / "revision_auto.png"),
                                        full_page=True)
                        resumen.append({"url": cand["url"], "estado": "listo",
                                        "titulo": cand["titulo"],
                                        "imagenes_antes": imagenes_antes,
                                        "imagen_anadida": imagen_anadida})
                        break
                    except Exception as e:
                        try:
                            page.screenshot(path=str(BASE / "data" / "error_auto.png"),
                                            full_page=False)
                        except Exception:
                            pass
                        resumen.append({"url": cand.get("url"), "estado": "error",
                                        "detalle": f"{type(e).__name__}"})
                        continue
                data = resumen
            elif accion == "flujo_prueba":
                pasos = []
                page.goto("https://www.chollometro.com/", wait_until="domcontentloaded")
                page.wait_for_timeout(2000)
                page.get_by_text("Comparte", exact=True).first.click(timeout=8000)
                page.wait_for_timeout(2500)
                page.get_by_text("Oferta o promoción", exact=True).first.click(timeout=8000)
                page.wait_for_timeout(2500)
                page.locator("#link").first.click(timeout=6000)
                page.locator("#link").first.type(orden["url"], delay=25)
                page.wait_for_timeout(900)
                page.get_by_role("button", name="¡Empecemos!").first.click(timeout=8000)
                page.wait_for_timeout(6000)
                pasos.append("link")

                page.get_by_placeholder("Indica de qué producto o promoción se trata.").first.type(
                    orden["titulo"], delay=30)
                page.wait_for_timeout(1200)
                pasos.append("titulo")

                precios = page.get_by_placeholder("0.00")
                precios.nth(0).click()
                precios.nth(0).fill("")
                page.wait_for_timeout(300)
                precios.nth(0).type(str(orden["actual"]), delay=100)
                page.wait_for_timeout(800)
                precios.nth(1).click()
                precios.nth(1).fill("")
                page.wait_for_timeout(300)
                precios.nth(1).type(str(orden["habitual"]), delay=100)
                page.wait_for_timeout(1200)
                pasos.append("precios")

                try:
                    page.evaluate("""() => {
                        const c=[...document.querySelectorAll('button,label,span,div')]
                            .filter(e=>e.textContent.trim()==='Online');
                        if(c.length) c[c.length-1].click();
                    }""")
                    page.wait_for_timeout(900)
                    pasos.append("online")
                except Exception:
                    pass

                page.screenshot(path=str(BASE / "data" / "paso_esencial.png"),
                                full_page=True)

                # siguiente paso: descripción
                try:
                    page.get_by_role("button", name="Siguiente").first.click(timeout=6000)
                    page.wait_for_timeout(3000)
                    pasos.append("siguiente")
                except Exception:
                    pass

                data = {"pasos": pasos, "url": page.url,
                        "campos": page.evaluate("""() => [...document.querySelectorAll(
                            'input,textarea,[contenteditable="true"],select')].map((e,i)=>({
                            i, tag:e.tagName, ph:e.getAttribute('placeholder'),
                            id:e.id||null, aria:e.getAttribute('aria-label')}))"""),
                        "texto": page.inner_text("body")[:600]}
            elif accion == "empezar_link":
                page.locator("#link").first.click(timeout=6000)
                page.locator("#link").first.fill(orden["url"])
                page.wait_for_timeout(800)
                try:
                    page.get_by_role("button", name="¡Empecemos!").first.click(timeout=6000)
                except Exception:
                    page.get_by_text("¡Empecemos!", exact=True).first.click(timeout=6000)
                page.wait_for_timeout(6000)
                data = page.evaluate("""() => {
                    const campos = [...document.querySelectorAll(
                        'input,textarea,[contenteditable="true"],select')].map((e,i) => {
                        const lab = e.closest('div')?.querySelector('label');
                        return {i, tag:e.tagName, type:e.getAttribute('type'),
                                ph:e.getAttribute('placeholder'), id:e.id||null,
                                valor:(e.value||'').slice(0,80),
                                aria:e.getAttribute('aria-label'),
                                label: lab ? lab.textContent.trim() : null};
                    });
                    const botones = [...document.querySelectorAll('button')]
                        .map(e=>e.textContent.trim()).filter(Boolean).slice(0,30);
                    const textos = [...document.querySelectorAll('label,h1,h2,h3,legend')]
                        .map(e=>e.textContent.trim()).filter(Boolean).slice(0,40);
                    return {url: location.href, campos, botones, textos};
                }""")
            elif accion == "iniciar_oferta":
                page.get_by_text("Oferta o promoción", exact=True).first.click(timeout=8000)
                page.wait_for_timeout(2500)
                data = page.evaluate("""() => {
                    const campos = [...document.querySelectorAll(
                        'input,textarea,[contenteditable="true"],select')].map((e,i) => {
                        const lab = e.closest('div')?.querySelector('label');
                        return {i, tag:e.tagName, type:e.getAttribute('type'),
                                ph:e.getAttribute('placeholder'), id:e.id||null,
                                aria:e.getAttribute('aria-label'),
                                label: lab ? lab.textContent.trim() : null};
                    });
                    const textos = [...document.querySelectorAll('label,h1,h2,h3,legend')]
                        .map(e=>e.textContent.trim()).filter(Boolean).slice(0,40);
                    const botones = [...document.querySelectorAll('button')]
                        .map(e=>e.textContent.trim()).filter(Boolean).slice(0,25);
                    return {url: location.href, campos, textos, botones};
                }""")
            elif accion == "form_dump":
                # abre "Comparte" y devuelve los campos del formulario
                try:
                    page.get_by_text("Comparte", exact=True).first.click(timeout=6000)
                except Exception:
                    page.get_by_role("button", name="Comparte").first.click(timeout=6000)
                page.wait_for_timeout(2500)
                data = page.evaluate("""() => {
                    const campos = [...document.querySelectorAll(
                        'input,textarea,[contenteditable="true"],select')].map((e,i) => {
                        const lab = e.closest('div')?.querySelector('label');
                        return {i, tag:e.tagName, type:e.getAttribute('type'),
                                name:e.getAttribute('name'), ph:e.getAttribute('placeholder'),
                                id:e.id||null, aria:e.getAttribute('aria-label'),
                                label: lab ? lab.textContent.trim() : null};
                    });
                    const textos = [...document.querySelectorAll('label,h1,h2,h3,legend')]
                        .map(e=>e.textContent.trim()).filter(Boolean).slice(0,40);
                    const botones = [...document.querySelectorAll('button')]
                        .map(e=>e.textContent.trim()).filter(Boolean).slice(0,25);
                    return {url: location.href, campos, textos, botones};
                }""")
            elif accion == "state":                data = {"url": page.url, "titulo": page.title(),
                        "logueado": page.get_by_text("Inicia sesión", exact=True).count() == 0,
                        "texto": page.inner_text("body")[:400]}
            elif accion == "probe_galeria":
                page.goto("https://www.chollometro.com/", wait_until="domcontentloaded")
                page.wait_for_timeout(1800)
                page.get_by_text("Comparte", exact=True).first.click(timeout=8000)
                page.wait_for_timeout(2200)
                page.get_by_text("Oferta o promoción", exact=True).first.click(timeout=8000)
                page.wait_for_timeout(2200)
                page.locator("#link").first.click(timeout=6000)
                page.locator("#link").first.type(orden["url"], delay=15)
                page.wait_for_timeout(700)
                page.get_by_role("button", name="¡Empecemos!").first.click(timeout=8000)
                page.wait_for_timeout(6000)
                try:
                    seguir = page.get_by_text("No, continuar con el siguiente paso")
                    if seguir.count():
                        seguir.first.click(timeout=5000)
                        page.wait_for_timeout(4000)
                except Exception:
                    pass
                t = page.get_by_placeholder(
                    "Indica de qué producto o promoción se trata.").first
                t.click(); t.fill(""); page.wait_for_timeout(250)
                t.type(orden.get("titulo", "Prueba"), delay=12)
                page.wait_for_timeout(600)
                precios = page.get_by_placeholder("0.00")
                precios.nth(0).click(); precios.nth(0).fill("")
                page.wait_for_timeout(250)
                precios.nth(0).type("10.00", delay=40)
                page.wait_for_timeout(400)
                precios.nth(1).click(); precios.nth(1).fill("")
                page.wait_for_timeout(250)
                precios.nth(1).type("20.00", delay=40)
                page.wait_for_timeout(600)
                page.evaluate("""() => {
                    const c=[...document.querySelectorAll('button,label,span,div')]
                        .filter(e=>e.textContent.trim()==='Online');
                    if(c.length) c[c.length-1].click();
                }""")
                page.wait_for_timeout(900)
                page.get_by_role("button", name="Siguiente").first.click(timeout=6000)
                page.wait_for_timeout(3500)
                antes = page.evaluate(
                    "() => document.querySelectorAll("
                    "'.threadSubmission-gallery--thumbnail img').length")
                despues = antes
                error_img = None
                if orden.get("imagen"):
                    try:
                        campo = page.locator('input[name="url"]').first
                        campo.click(timeout=5000)
                        campo.type(orden["imagen"], delay=8)
                        page.wait_for_timeout(900)
                        page.locator(
                            'button[data-t="uploadImgViaUrl"]'
                        ).first.click(timeout=5000)
                        page.wait_for_timeout(4000)
                        despues = page.evaluate(
                            "() => document.querySelectorAll("
                            "'.threadSubmission-gallery--thumbnail img').length")
                    except Exception as e:
                        error_img = f"{type(e).__name__}: {e}"
                data = {
                    "url": page.url,
                    "imagenes_antes": antes,
                    "imagenes_despues": despues,
                    "error_imagen": error_img,
                    "textos": [e for e in page.evaluate(
                        "() => [...document.querySelectorAll('p,label,span')]"
                        ".map(e => (e.textContent || '').trim())") if e][-8:],
                }
            elif accion == "goto":
                page.goto(orden["url"], wait_until="domcontentloaded")
                page.wait_for_timeout(1800)
                data = page.url
            elif accion == "click":
                if orden.get("selector"):
                    page.locator(orden["selector"]).first.click(timeout=6000)
                else:
                    page.get_by_text(orden["texto"], exact=orden.get("exacto", False)).first.click(timeout=6000)
                page.wait_for_timeout(1200)
                data = "ok"
            elif accion == "fill":
                el = page.locator(orden["selector"]).first
                el.click(timeout=5000)
                el.fill("")
                page.wait_for_timeout(300)
                el.type(orden.get("valor", ""), delay=orden.get("delay", 45))
                data = "ok"
            elif accion == "eval":
                data = page.evaluate(orden["script"])
            elif accion == "screenshot":
                ruta = str(BASE / orden.get("ruta", "data/pantalla.png"))
                page.screenshot(path=ruta, full_page=orden.get("full", False))
                data = ruta
            elif accion == "wait":
                page.wait_for_timeout(int(orden.get("ms", 1000)))
                data = "ok"
            else:
                data = "acción desconocida"
            responder({"ok": True, "id": oid, "data": data})
        except Exception as e:
            responder({"ok": False, "id": oid, "error": f"{type(e).__name__}: {e}"})
