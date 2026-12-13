# -*- coding: utf-8 -*-
"""
Plantilla de publicación con más gancho.

Estructura (basada en los canales que mejor convierten):
  🔥 -50% en pienso sin cereales para perros   <- gancho
  Título del producto con specs
  ❌ Antes: 49,98 €
  ✅ Ahora: 24,99 €  (ahorras 24,99 €)
  🏪 Tienda
  👉 Enlace
  #mascotas #perros #pienso
"""
import re
import unicodedata


def _norm(s):
    s = unicodedata.normalize("NFD", (s or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


TIPOS = [
    (("pienso", "alimento seco", "comida seca"), "pienso", "🍖"),
    (("arena",), "arena", "🧹"),
    (("snack", "golosina", "chuche", "premio", "galleta"), "snacks", "🦴"),
    (("comida humeda", "lata", "pate", "mousse", "sobre"), "comida húmeda", "🥫"),
    (("juguete", "pelota", "kong", "mordedor", "rascador"), "juguetes", "🎾"),
    (("cama", "cojin", "colchoneta"), "camas", "🛏️"),
    (("fuente",), "fuentes de agua", "💧"),
    (("arenero",), "areneros", "🧺"),
    (("transportin", "jaula"), "transportines", "🚚"),
    (("antiparasit", "pipeta", "collar", "pulga", "garrapata",
      "desparasit", "frontline", "frontpro"), "antiparasitarios", "💊"),
    (("cepillo", "furminator", "cortaunas"), "cuidado e higiene", "✂️"),
    (("arnes", "correa", "collar"), "paseo", "🦮"),
    (("comedero", "bebedero"), "comederos", "🍽️"),
]

ANIMALES = [
    (("perro", "cachorro", "canine", "canino", "dog"), ("perros", "🐕")),
    (("gato", "gatito", "feline", "felino", "cat"), ("gatos", "🐈")),
    (("hamster", "roedor", "conejo", "cobaya"), ("roedores", "🐹")),
    (("pajaro", "loro", "periquito"), ("pájaros", "🦜")),
    (("pez", "acuario", "pecera"), ("peces", "🐠")),
]


def _detectar(titulo):
    t = _norm(titulo)
    tipo = emoji_tipo = None
    for claves, nombre, emoji in TIPOS:
        if any(k in t for k in claves):
            tipo, emoji_tipo = nombre, emoji
            break
    animal, emoji_animal = None, None
    for claves, (nombre, emoji) in ANIMALES:
        if any(k in t for k in claves):
            animal, emoji_animal = nombre, emoji
            break
    return tipo, emoji_tipo, animal, emoji_animal


def _hashtags(titulo, tienda, tipo, animal):
    tags = ["#chollos", "#ofertas", "#mascotas"]
    if animal:
        tags.append("#" + animal)
    if tipo:
        tags.append("#" + tipo.split()[0].replace(" ", ""))
    if tienda:
        tags.append("#" + tienda)
    # sin duplicados, máximo 5
    vistos, out = set(), []
    for t in tags:
        if t not in vistos:
            vistos.add(t)
            out.append(t)
    return " ".join(out[:5])


def _limpiar_titulo(titulo):
    """Quita prefijos de tienda y recorta a algo legible."""
    t = re.sub(r"\s+", " ", titulo).strip()
    t = re.sub(r"^(Robot aspirador|Auriculares inalámbricos|Smartwatch|"
               r"Freidora de aire|Aspirador escoba|Aspirador sin bolsa)\s*-\s*",
               "", t, flags=re.I)
    return t


def _limpiar_url(url):
    """Amazon: deja la URL canónica /dp/ASIN (sin parámetros de sesión)."""
    m = re.search(r"/(?:dp|gp/product)/([A-Z0-9]{10})", url or "")
    if m and "amazon." in (url or ""):
        dominio = re.match(r"https?://[^/]+", url).group(0)
        return f"{dominio}/dp/{m.group(1)}"
    return url


def _cfg_blog():
    """Configuración del blog (para decidir si Amazon va vía blog)."""
    try:
        import yaml
        from pathlib import Path
        cfg = yaml.safe_load((Path(__file__).parent / "config.yaml")
                             .read_text(encoding="utf-8"))
        return cfg.get("blog") or {}
    except Exception:
        return {}


def texto_publicacion(d, afiliados=None, seccion=None):
    import afiliados as af

    if seccion is None:
        seccion = {"mascotas": "MASCOTAS"}.get(d.get("categoria"), "CHOLLOS")

    titulo = _limpiar_titulo(d["titulo"])
    if len(titulo) > 130:
        titulo = titulo[:127] + "..."
    esc = lambda s: s.replace("<", "&lt;").replace(">", "&gt;")

    dto = d.get("descuento")
    tipo, emoji_tipo, animal, emoji_animal = _detectar(titulo)

    # ---- gancho ----
    emoji = emoji_animal or emoji_tipo or "🔥"
    if dto and tipo and animal:
        gancho = f"{emoji} <b>-{dto}% en {tipo} para {animal}</b>"
    elif dto and tipo:
        gancho = f"{emoji} <b>-{dto}% en {tipo}</b>"
    elif dto:
        gancho = f"{emoji} <b>¡-{dto}% de descuento!</b>"
    elif d.get("promo"):
        gancho = f"{emoji} <b>{esc(d['promo'].capitalize())}</b>"
    else:
        gancho = f"{emoji} <b>Chollo de {seccion.lower()}</b>"

    lineas = [f"🔥 <b>{seccion}</b>", gancho, "", f"<b>{esc(titulo)}</b>"]

    # qué es exactamente: "Pienso para gatos", "Comida húmeda para perros"...
    try:
        import detalles
        info = detalles.analizar(titulo)
        if info["tipo"]:
            etiqueta = info["tipo"].capitalize()
            if info["animal"]:
                etiqueta += f" para {info['animal']}"
            formato = d.get("formato") or info["formato"]
            extra = " · ".join(x for x in (formato, info["marca"]) if x)
            lineas.append("")
            lineas.append(f"🛒 <b>{esc(etiqueta)}</b>"
                          + (f" · {esc(extra)}" if extra else ""))
    except Exception:
        pass

    lineas.append("")

    # ---- precios estilo ❌/✅ ----
    if d.get("precio_anterior"):
        antes = f"{d['precio_anterior']:.2f}".replace(".", ",")
        ahora = f"{d['precio']:.2f}".replace(".", ",")
        ahorro = f"{d['precio_anterior'] - d['precio']:.2f}".replace(".", ",")
        lineas.append(f"❌ Antes: <s>{antes} €</s>")
        lineas.append(f"✅ Ahora: <b>{ahora} €</b>  <i>(ahorras {ahorro} €)</i>")
    else:
        solo = f"{d['precio']:.2f}".replace(".", ",")
        lineas.append(f"✅ <b>{solo} €</b>")

    # cupón: si la oferta no lo trae, se busca uno activo de esa tienda
    if not d.get("cupon"):
        try:
            import db
            cup = db.cupon_para(d["tienda"], titulo)
            if cup:
                d = {**d, "cupon": cup["codigo"]}
        except Exception:
            pass

    if d.get("cupon"):
        lineas.append(f"🎟️ Cupón: <code>{esc(d['cupon'])}</code>")

    if d.get("promo"):
        lineas.append(f"🎁 <b>Promo:</b> {esc(d['promo'])}")
        try:
            import chollometro
            ahora, antes, _ = chollometro.precio_par(d)
            if ahora and antes:
                lineas.append(f"🧮 <b>2 unidades: {f'{ahora:.2f}'.replace('.', ',')} €</b>"
                              f"  <i>(antes {f'{antes:.2f}'.replace('.', ',')} €)</i>")
        except Exception:
            pass

    if d.get("minimo_historico") and d.get("precio_minimo"):
        lineas.append(f"📉 <b>Mínimo histórico</b> (visto a {d['precio_minimo']:.2f} €)")

    lineas.append(f"🏪 {d['tienda'].capitalize()}")
    lineas.append("")
    url = af.con_afiliado({**d, "url": _limpiar_url(d.get("url"))}, afiliados or {})
    # Amazon: mejor llevar el clic a la página del blog (política de Amazon)
    blog = _cfg_blog()
    if (d.get("tienda") == "amazon" and blog.get("amazon_via_blog")
            and blog.get("base_url")):
        url = f"{blog['base_url'].rstrip('/')}/oferta/{d['id']}.html"
    lineas.append(f'👉 <a href="{url}">Ver oferta</a>')
    lineas.append("")
    lineas.append(_hashtags(titulo, d["tienda"], tipo, animal))
    return "\n".join(lineas)[:1024]
