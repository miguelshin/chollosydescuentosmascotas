# -*- coding: utf-8 -*-
"""
Genera un blog estático a partir de las ofertas (data/pending.json).

Salida en ./site:
    index.html               portada con las ofertas
    oferta/<id>.html         una página por oferta
    acerca.html, contacto.html, privacidad.html, afiliados.html
    assets/style.css, assets/logo.svg
    robots.txt, sitemap.xml

Se puede regenerar tras cada búsqueda: python sitio.py
"""
import json
import re
import unicodedata
from datetime import datetime
from html import escape
from pathlib import Path

import yaml

BASE = Path(__file__).parent
SITE = BASE / "docs"
PENDING = BASE / "data" / "pending.json"

SITIO = "Chollos y Descuentos Mascotas"
TELEGRAM = "https://t.me/chollosyofertasmascotas"
BASE_URL = "https://TUUSUARIO.github.io/chollosydescuentosmascotas"
EMAIL = "miguelaob@gmail.com"                     # obligatorio para Amazon
MAX_PORTADA = 48
CATEGORIAS_BLOG = ["mascotas"]      # el blog es del nicho de mascotas

CSS = """
:root{--verde:#0d9488;--lima:#84cc16;--fondo:#f8fafc;--texto:#0f172a;--gris:#64748b}
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
color:var(--texto);background:var(--fondo);line-height:1.55}
header{background:linear-gradient(135deg,var(--verde),var(--lima));color:#fff;padding:18px 16px}
.brand{display:flex;align-items:center;gap:12px;max-width:960px;margin:0 auto}
.brand img{width:46px;height:46px;border-radius:12px;background:#fff}
.brand h1{font-size:19px;margin:0}
.brand h1 a{color:#fff;text-decoration:none}
.brand p{margin:2px 0 0;font-size:12px;opacity:.92}
main{max-width:960px;margin:24px auto;padding:0 16px}
h2{font-size:21px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:16px}
.card{background:#fff;border-radius:14px;overflow:hidden;box-shadow:0 1px 3px rgba(15,23,42,.08);
display:flex;flex-direction:column;transition:transform .15s}
.card:hover{transform:translateY(-2px)}
.card .foto{height:170px;background:#fff;display:flex;align-items:center;justify-content:center}
.card .foto img{max-width:100%;max-height:100%;object-fit:contain;padding:8px}
.card .cuerpo{padding:12px;display:flex;flex-direction:column;gap:7px;flex:1}
.badge{display:inline-block;background:#fee2e2;color:#b91c1c;font-weight:700;
font-size:13px;padding:3px 8px;border-radius:999px;width:fit-content}
.card h3{font-size:14px;margin:0;line-height:1.35}
.card h3 a{color:inherit;text-decoration:none}
.precio{margin-top:auto;font-size:19px;font-weight:800;color:var(--verde)}
.precio s{font-size:13px;color:var(--gris);font-weight:400;margin-left:6px}
.btn{display:block;text-align:center;background:var(--verde);color:#fff;text-decoration:none;
padding:11px 14px;border-radius:10px;font-weight:700;margin-top:8px}
.btn.sec{background:#0f172a}
.aviso{background:#fff7ed;border:1px solid #fed7aa;color:#7c2d12;padding:12px 14px;
border-radius:10px;font-size:14px;margin:18px 0}
footer{max-width:960px;margin:40px auto;padding:20px 16px;border-top:1px solid #e2e8f0;
font-size:13px;color:var(--gris)}
footer a{color:var(--gris);margin-right:12px}
.foto-grande{max-width:420px;width:100%;display:block;margin:0 auto 16px}
.datos{background:#fff;border-radius:12px;padding:16px;margin:16px 0}
.datos table{width:100%;border-collapse:collapse}
.datos td{padding:7px 0;border-bottom:1px solid #f1f5f9}
.datos td:last-child{text-align:right;font-weight:700}
"""

SIN_IMAGEN = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
<rect width="200" height="200" fill="#f1f5f9"/>
<circle cx="100" cy="88" r="34" fill="#cbd5e1"/>
<circle cx="62" cy="58" r="14" fill="#cbd5e1"/>
<circle cx="138" cy="58" r="14" fill="#cbd5e1"/>
<rect x="56" y="136" width="88" height="12" rx="6" fill="#e2e8f0"/>
<rect x="72" y="156" width="56" height="10" rx="5" fill="#e2e8f0"/>
</svg>"""


def normaliza(s):
    s = unicodedata.normalize("NFD", (s or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def e(txt):
    return escape(str(txt or ""))


def limpiar_titulo(t):
    t = re.sub(r"\s+", " ", t or "").strip()
    return re.sub(r"^(Robot aspirador|Auriculares inalámbricos|Smartwatch|"
                  r"Freidora de aire|Aspirador escoba|Aspirador sin bolsa)\s*-\s*",
                  "", t, flags=re.I)


def limpiar_url(url):
    """Amazon: deja la URL canónica /dp/ASIN, sin parámetros de sesión."""
    m = re.search(r"/(?:dp|gp/product)/([A-Z0-9]{10})", url or "")
    if m and "amazon." in (url or ""):
        dominio = re.match(r"https?://[^/]+", url).group(0)
        return f"{dominio}/dp/{m.group(1)}"
    return url


def cargar_todas():
    """Todas las ofertas de las categorías del blog (para generar sus páginas)."""
    ofertas = json.loads(PENDING.read_text(encoding="utf-8"))
    return [d for d in ofertas
            if d.get("estado") != "descartada" and d.get("precio")
            and (not CATEGORIAS_BLOG or d.get("categoria") in CATEGORIAS_BLOG)]


def cargar_ofertas():
    ofertas = json.loads(PENDING.read_text(encoding="utf-8"))
    activas = [d for d in ofertas
               if d.get("estado") != "descartada" and d.get("precio")
               and (not CATEGORIAS_BLOG or d.get("categoria") in CATEGORIAS_BLOG)]
    # primero las que tienen imagen, luego por descuento
    activas.sort(key=lambda d: (0 if d.get("imagen") else 1,
                                -(d.get("descuento") or 0),
                                d.get("precio") or 0))
    vistos, unicas = set(), []
    for d in activas:
        clave = normaliza(limpiar_titulo(d["titulo"]))[:70]
        if clave in vistos:
            continue
        vistos.add(clave)
        unicas.append(d)
    return unicas


def texto_oferta(d):
    """Texto propio de la página (evita 'contenido fino' que Amazon penaliza)."""
    titulo = limpiar_titulo(d["titulo"])
    dto = d.get("descuento") or 0
    tienda = d["tienda"].capitalize()
    if d.get("precio_anterior"):
        primero = (f"Ahora mismo puedes encontrar <strong>{e(titulo)}</strong> por "
                   f"<strong>{d['precio']:.2f} €</strong> en {tienda}, frente a los "
                   f"{d['precio_anterior']:.2f} € habituales: un "
                   f"<strong>{dto} % de descuento</strong> y un ahorro de "
                   f"{d['precio_anterior'] - d['precio']:.2f} €.")
    else:
        primero = (f"Ahora mismo puedes encontrar <strong>{e(titulo)}</strong> por "
                   f"<strong>{d['precio']:.2f} €</strong> en {tienda}.")
    if d.get("promo"):
        primero += (f" Además hay una promoción vigente: "
                    f"<strong>{e(d['promo'])}</strong>.")
    parrafos = [primero]

    txt = normaliza(titulo)
    if "pienso" in txt or "alimento" in txt:
        parrafos.append(
            "El pienso es el gasto recurrente más importante de un perro o un gato. "
            "Aprovechar las bajadas de precio para comprar varias bolsas es una de las "
            "formas más sencillas de ahorrar durante el año, siempre que respetes la "
            "fecha de caducidad y guardes el producto en un lugar seco y cerrado.")
    elif "arena" in txt:
        parrafos.append(
            "La arena es otro consumible que se compra casi a ciegas. Cuando aparece una "
            "bajada clara merece la pena aprovechar, sobre todo si es aglomerante y sin "
            "perfumes fuertes: los gatos con olfato sensible las aceptan mejor y se "
            "ensucia menos el arenero.")
    elif "juguete" in txt:
        parrafos.append(
            "Los juguetes ayudan a mantener activa a la mascota y reducen el estrés "
            "cuando se queda sola en casa. Antes de comprar conviene revisar que no "
            "tengan piezas pequeñas que se puedan desprender y que el tamaño sea "
            "adecuado para el animal.")
    elif "fuente" in txt:
        parrafos.append(
            "Una fuente anima a beber a gatos y perros, algo especialmente útil en "
            "gatos, que suelen hidratarse poco. Los filtros deben cambiarse con "
            "regularidad para que el agua se mantenga limpia y el motor dure.")
    elif "antiparasit" in txt or "pipeta" in txt or "collar" in txt:
        parrafos.append(
            "Los antiparasitarios son un producto sanitario: revisa siempre la edad y el "
            "peso recomendados para tu animal y, si tienes dudas, consulta con tu "
            "veterinario antes de aplicarlo.")
    elif "cama" in txt or "cojin" in txt:
        parrafos.append(
            "Una cama adecuada mejora el descanso y protege las articulaciones, sobre "
            "todo en animales mayores. Fíjate en que la funda sea lavable: es lo que "
            "marca la diferencia a medio plazo.")
    else:
        parrafos.append(
            "Antes de comprar, compara el precio con otros comercios y revisa las "
            "opiniones sobre tallas y materiales: en accesorios para mascotas las "
            "medidas son la causa más habitual de devolución.")

    parrafos.append(
        "Publicamos ofertas como esta a diario en nuestro canal de Telegram, donde "
        "avisamos solo cuando el precio baja de verdad y no cuando sube disfrazado de "
        "descuento.")
    return "\n".join(f"<p>{p}</p>" for p in parrafos)


def pagina(titulo, cuerpo, descripcion="", raiz="", ruta_rel="index.html", imagen=None):
    og = f'<meta property="og:image" content="{e(imagen)}">' if imagen else ""
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descripcion)}">
{og}
<link rel="canonical" href="{BASE_URL}/{ruta_rel}">
<link rel="icon" href="{raiz}assets/logo.svg">
<style>{CSS}</style>
</head>
<body>
<header>
  <div class="brand">
    <img src="{raiz}assets/logo.svg" alt="Logo {SITIO}">
    <div>
      <h1><a href="{raiz}index.html">{SITIO}</a></h1>
      <p>Ofertas verificadas para tu mascota, cada día</p>
    </div>
  </div>
</header>
<main>
{cuerpo}
</main>
<footer>
  <a href="{raiz}acerca.html">Acerca de</a>
  <a href="{raiz}contacto.html">Contacto</a>
  <a href="{raiz}privacidad.html">Privacidad</a>
  <a href="{raiz}afiliados.html">Aviso de afiliados</a>
  <a href="{TELEGRAM}">Canal de Telegram</a>
  <p>© {datetime.now().year} {SITIO}. Los precios pueden cambiar: comprueba siempre
  el precio final en la tienda.</p>
</footer>
</body>
</html>"""


def tarjeta(d, raiz=""):
    dto = d.get("descuento")
    precio_ant = (f"<s>{d['precio_anterior']:.2f} €</s>"
                  if d.get("precio_anterior") else "")
    badge = f'<span class="badge">-{dto} %</span>' if dto else ""
    foto = (f'<img src="{e(d["imagen"])}" alt="{e(limpiar_titulo(d["titulo"])[:80])}" '
            f'loading="lazy">') if d.get("imagen") else SIN_IMAGEN
    return f"""<article class="card">
  <a class="foto" href="{raiz}oferta/{d['id']}.html">{foto}</a>
  <div class="cuerpo">
    {badge}
    <h3><a href="{raiz}oferta/{d['id']}.html">{e(limpiar_titulo(d['titulo'])[:95])}</a></h3>
    <div class="precio">{d['precio']:.2f} € {precio_ant}</div>
    <a class="btn" href="{raiz}oferta/{d['id']}.html">Ver oferta</a>
  </div>
</article>"""


def generar(afiliados):
    import afiliados as af

    SITE.mkdir(exist_ok=True)
    (SITE / "oferta").mkdir(exist_ok=True)
    (SITE / "assets").mkdir(exist_ok=True)
    (SITE / "assets" / "style.css").write_text(CSS, encoding="utf-8")

    ofertas = cargar_ofertas()
    todas = cargar_todas()
    portada = ofertas[:MAX_PORTADA]

    tarjetas = "\n".join(tarjeta(d) for d in portada)
    cuerpo_index = f"""
<h2>Últimas ofertas para mascotas</h2>
<p style="color:#64748b">Precios comprobados el {datetime.now():%d/%m/%Y}. Haz clic en
una oferta para ver el detalle y el precio actual en la tienda.</p>
<div class="grid">
{tarjetas}
</div>
<div class="aviso">🔔 Publicamos cada oferta en Telegram en cuanto la detectamos:
<a href="{TELEGRAM}">únete al canal</a>.</div>
"""
    (SITE / "index.html").write_text(
        pagina(f"{SITIO} — Ofertas y chollos para perros y gatos", cuerpo_index,
               "Ofertas y descuentos verificados en piensos, arena, juguetes y "
               "accesorios para perros y gatos. Actualizado a diario.",
               raiz=""), encoding="utf-8")

    for d in todas:
        url_af = af.con_afiliado({**d, "url": limpiar_url(d["url"])}, afiliados)
        relacionadas = [x for x in ofertas if x["id"] != d["id"]][:3]
        rel_html = "\n".join(tarjeta(x, raiz="../") for x in relacionadas)
        datos = [("Tienda", d["tienda"].capitalize()),
                 ("Precio actual", f"{d['precio']:.2f} €")]
        if d.get("precio_anterior"):
            datos.append(("Precio anterior", f"{d['precio_anterior']:.2f} €"))
        if d.get("descuento"):
            datos.append(("Descuento", f"{d['descuento']} %"))
        if d.get("promo"):
            datos.append(("Promoción", d["promo"]))
        if d.get("minimo_historico") and d.get("precio_minimo"):
            datos.append(("Mínimo histórico", f"{d['precio_minimo']:.2f} €"))
        filas = "".join(f"<tr><td>{e(k)}</td><td>{e(v)}</td></tr>" for k, v in datos)
        foto = (f'<img class="foto-grande" src="{e(d["imagen"])}" '
                f'alt="{e(limpiar_titulo(d["titulo"])[:80])}">'
                if d.get("imagen") else "")
        cuerpo = f"""
<p><a href="../index.html" style="color:#0d9488;text-decoration:none">← Todas las ofertas</a></p>
<h2>{e(limpiar_titulo(d['titulo']))}</h2>
{texto_oferta(d)}
{foto}
<div class="datos"><table>{filas}</table></div>
<a class="btn" href="{e(url_af)}" rel="nofollow sponsored noopener" target="_blank">
Ver precio en {e(d['tienda'].capitalize())}</a>
<a class="btn sec" href="{TELEGRAM}">Recibir más ofertas en Telegram</a>
<p style="font-size:12px;color:#64748b">Este enlace puede ser de afiliado: si compras
a través de él podemos recibir una comisión, sin coste extra para ti.</p>
<h2>Otras ofertas que te pueden interesar</h2>
<div class="grid">{rel_html}</div>
"""
        (SITE / "oferta" / f"{d['id']}.html").write_text(
            pagina(f"{limpiar_titulo(d['titulo'])[:70]} — {d['precio']:.2f} € | {SITIO}",
                   cuerpo,
                   f"{limpiar_titulo(d['titulo'])[:120]} por {d['precio']:.2f} €"
                   + (f" ({d['descuento']} % de descuento)" if d.get("descuento") else ""),
                   raiz="../", ruta_rel=f"oferta/{d['id']}.html",
                   imagen=d.get("imagen")), encoding="utf-8")

    legales = {
        "acerca.html": ("Acerca de", f"""
<h2>Quién está detrás de {SITIO}</h2>
<p>Somos un proyecto independiente que rastrea a diario las principales tiendas de
productos para mascotas en España para encontrar bajadas de precio reales.</p>
<p>Publicamos solo ofertas con un descuento verificable, comparando el precio actual
con el precio anterior del propio comercio. No inventamos porcentajes: si no hay un
descuento claro, no lo publicamos.</p>
<p>También puedes recibir las ofertas al momento en nuestro
<a href="{TELEGRAM}">canal de Telegram</a>.</p>
"""),
        "contacto.html": ("Contacto", f"""
<h2>Contacto</h2>
<p>Para cualquier consulta, corrección de una oferta o propuesta de colaboración:</p>
<p><strong>{EMAIL}</strong></p>
<p>Respondemos normalmente en 24-48 horas laborables.</p>
"""),
        "privacidad.html": ("Política de privacidad", f"""
<h2>Política de privacidad</h2>
<p>Este sitio no recopila datos personales de forma directa: no hay formularios de
registro ni comentarios.</p>
<p>Al hacer clic en un enlace de tienda, el comercio correspondiente puede instalar
cookies propias para atribuir la venta. Puedes consultar su política en su web.</p>
<p>Si nos escribes por correo, tus datos se usan únicamente para responderte y no se
ceden a terceros.</p>
<p>Contacto: {EMAIL}</p>
"""),
        "afiliados.html": ("Aviso de afiliados", f"""
<h2>Aviso de afiliados</h2>
<p>{SITIO} participa en programas de afiliación, entre ellos Amazon Asociados y las
redes Awin y Tradedoubler. Esto significa que, si compras a través de algunos de
nuestros enlaces, podemos recibir una comisión.</p>
<p>El precio que pagas es exactamente el mismo. La comisión la abona la tienda y no
influye en qué ofertas publicamos: seleccionamos por precio y calidad.</p>
"""),
    }
    for archivo, (titulo, cuerpo) in legales.items():
        (SITE / archivo).write_text(
            pagina(f"{titulo} | {SITIO}", cuerpo, titulo, raiz="", ruta_rel=archivo),
            encoding="utf-8")

    urls = ([f"{BASE_URL}/index.html"]
            + [f"{BASE_URL}/oferta/{d['id']}.html" for d in portada]
            + [f"{BASE_URL}/{a}" for a in ("acerca.html", "contacto.html",
                                           "privacidad.html", "afiliados.html")])
    sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
               + "\n".join(f"  <url><loc>{u}</loc></url>" for u in urls)
               + "\n</urlset>\n")
    (SITE / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    (SITE / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n", encoding="utf-8")

    print(f"Blog generado en {SITE}")
    print(f"  {len(ofertas)} ofertas únicas · {len(portada)} en portada")


if __name__ == "__main__":
    cfg = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))
    blog = cfg.get("blog") or {}
    if blog.get("base_url"):
        BASE_URL = blog["base_url"].rstrip("/")
    if blog.get("email"):
        EMAIL = blog["email"]
    if blog.get("sitio"):
        SITIO = blog["sitio"]
    generar(cfg.get("afiliados") or {})
