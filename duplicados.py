# -*- coding: utf-8 -*-
"""
Detección de ofertas ya publicadas en Chollometro.

Lee la página de resultados y extrae de cada tarjeta:
  título · precio · precio anterior · % · tienda · temperatura · fecha · estado

Reglas:
  * oferta ACTIVA del mismo producto y precio parecido (±5%) -> duplicado
  * oferta ACTIVA del mismo producto pero más cara -> se puede publicar
  * oferta TERMINADA -> no cuenta (se puede repetir)
"""
import re
import unicodedata

import puente

TOLERANCIA = 0.05


def normaliza(t):
    s = unicodedata.normalize("NFD", (t or "").lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9 ]", " ", s)


GENERICAS = {"nintendo", "switch", "playstation", "sony", "microsoft", "xbox",
             "juego", "juegos", "para", "con", "del", "los", "las", "the",
             "edicion", "fisica", "fisico", "nuevo", "nueva", "consola",
             "version", "standard", "estandar", "unidad", "pack"}


def palabras(t):
    return {w for w in normaliza(t).split()
            if len(w) > 2 and w not in GENERICAS}


def _num_modelo(t):
    return set(re.findall(r"\b\d{2,4}\b", normaliza(t)))


def parecido(a, b):
    """Mismo producto si comparten la mayoría de las palabras propias y los
    números de modelo/año coinciden (FC 27 no es FC 26)."""
    pa, pb = palabras(a), palabras(b)
    if not pa or not pb:
        return False
    na, nb = _num_modelo(a), _num_modelo(b)
    if na and nb and not (na & nb):
        return False
    comunes = pa & pb
    return len(comunes) / min(len(pa), len(pb)) >= 0.7


def _eur(t):
    if not t:
        return None
    m = re.search(r"(\d[\d.]*,\d{2})", t)
    if not m:
        return None
    try:
        return float(m.group(1).replace(".", "").replace(",", "."))
    except ValueError:
        return None


def _entero(t):
    m = re.search(r"(\d[\d.]*)", t or "")
    return int(m.group(1).replace(".", "")) if m else None


def _limpia(o):
    """Normaliza una tarjeta del worker."""
    estado = (o.get("estado") or "").strip() or None
    return {
        "titulo": (o.get("titulo") or "").strip(),
        "precio": _eur(o.get("precio_txt")),
        "precio_anterior": _eur(o.get("anterior_txt")),
        "descuento": _entero(o.get("badge")),
        "tienda": (o.get("tienda") or "").strip() or None,
        "temperatura": _entero(o.get("temperatura")),
        "imagen": o.get("imagen"),
        "estado": estado,
        "activa": not (estado or "").lower().startswith("termin"),
        "href": (o.get("href") or "").split("#")[0] or None,
    }


def buscar(q, espera=90):
    """Ofertas de Chollometro para una consulta, sin tarjetas repetidas."""
    r = puente.enviar("ofertas_chollo", q=q, espera=espera)
    if not r.get("ok"):
        raise RuntimeError(r.get("error") or "worker sin respuesta")
    out, vistos = [], set()
    for bruto in r.get("data") or []:
        o = _limpia(bruto)
        if not o["precio"]:
            continue
        clave = (o["href"], o["precio"])
        if clave in vistos:
            continue
        vistos.add(clave)
        o["url"] = ("https://www.chollometro.com" + o["href"]) if o["href"] else None
        out.append(o)
    return out


def plataforma(t):
    """'switch2' | 'switch' | 'ps5' | 'ps4' | 'xbox' | 'pc' | None"""
    s = normaliza(t)
    if "switch 2" in s or "switch2" in s:
        return "switch2"
    if "switch" in s:
        return "switch"
    if "ps5" in s or "playstation 5" in s:
        return "ps5"
    if "ps4" in s or "playstation 4" in s:
        return "ps4"
    if "xbox" in s:
        return "xbox"
    if "steam" in s or "windows" in s or " pc" in (" " + s):
        return "pc"
    return None


def _misma_plataforma(a, b):
    pa, pb = plataforma(a), plataforma(b)
    return pa is None or pb is None or pa == pb


TIENDA_PLAT = {"xbox": "xbox", "playstation store": "ps", "nintendo eshop": "nintendo",
               "steam": "pc", "gog": "pc", "epic games": "pc", "instant gaming": "pc",
               "g2a": "pc", "gamivo": "pc", "eneba": "pc", "loaded": "pc",
               "kinguin": "pc", "fanatical": "pc"}


def _plataforma_oferta(o):
    p = plataforma(o.get("titulo"))
    if p:
        return p
    return TIENDA_PLAT.get((o.get("tienda") or "").strip().lower())


def _plat_compatible(pa, pb):
    if pa is None or pb is None or pa == pb:
        return True
    if pb == "ps" and pa in ("ps4", "ps5"):
        return True
    if pb == "nintendo" and pa in ("switch", "switch2"):
        return True
    return False


def revisar(titulo, precio):
    """
    ¿Está ya publicada esta oferta?
    Devuelve: existe, duplicado, ofertas, activas, mas_barata, resumen,
              minimo_activo, minimo_historico
    """
    precio = float(precio)
    utiles = [w for w in normaliza(titulo).split() if w not in GENERICAS]
    q = " ".join(utiles[:3])
    ofertas = buscar(q)
    plat_cand = plataforma(titulo)
    parecidas = [o for o in ofertas
                 if parecido(titulo, o["titulo"])
                 and _plat_compatible(plat_cand, _plataforma_oferta(o))]
    activas = [o for o in parecidas if o["activa"]]

    def mismo_precio(o):
        return abs(o["precio"] - precio) <= max(0.6, precio * TOLERANCIA)

    candidatas = sorted(activas, key=lambda o: o["precio"])
    duplicado = next((o for o in candidatas if mismo_precio(o)), None)

    # ¿la nuestra es más barata que lo que hay activo? (regla de Chollometro:
    # >5% y más de 1 € de diferencia)
    mas_barata = None
    if activas and not duplicado:
        mejor = candidatas[0]
        if (mejor["precio"] - precio) > max(1.0, mejor["precio"] * TOLERANCIA):
            mas_barata = mejor

    minimo_activo = min((o["precio"] for o in activas), default=None)
    minimo_historico = min((o["precio"] for o in parecidas), default=None)

    resumen = []
    if duplicado:
        resumen.append(f"ya publicada a {duplicado['precio']:.2f} € en "
                       f"{duplicado['tienda'] or '?'} ({duplicado['estado'] or 'activa'})")
    elif activas:
        precios = sorted({o["precio"] for o in activas})
        resumen.append("hay ofertas activas a " +
                       ", ".join(f"{p:.2f} €" for p in precios[:4]))
    else:
        viejas = [o for o in parecidas if not o["activa"]]
        if viejas:
            resumen.append(f"solo hay ofertas terminadas "
                           f"({viejas[0]['estado']}), se puede repetir")

    return {
        "existe": bool(parecidas),
        "duplicado": bool(duplicado),
        "duplicado_dato": duplicado,
        "ofertas": sorted(parecidas, key=lambda o: (not o["activa"], o["precio"])),
        "activas": activas[:10],
        "mas_barata": mas_barata,
        "minimo_activo": minimo_activo,
        "minimo_historico": minimo_historico,
        "resumen": "; ".join(resumen),
    }


if __name__ == "__main__":
    import sys
    titulo = " ".join(sys.argv[1:]) or "Donkey Kong Bananza Nintendo Switch 2"
    r = revisar(titulo, 56.12)
    print("duplicado:", r["duplicado"], "|", r["resumen"])
    for o in r["ofertas"]:
        print(f"  {'ACTIVA ' if o['activa'] else 'terminó'} {o['precio']:>7.2f} € "
              f"{(o['tienda'] or '?'):<12} {o['temperatura'] or '':>5} "
              f"{(o['estado'] or ''):<22} {o['titulo'][:50]}")
