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
from datetime import datetime

import puente

TOLERANCIA = 0.05
DIAS_RECIENTE = 31          # publicación activa con más de esto: ya es "antigua"
MESES_CORTOS = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6,
                "jul": 7, "ago": 8, "sep": 9, "oct": 10, "nov": 11, "dic": 12}


def antiguedad_dias(estado):
    """Días transcurridos según el texto del estado de una tarjeta.
    'Publicado hace 6 h' -> 0 · 'hace 4 sem' -> 28 · 'Publicado el 2 nov' -> días."""
    s = normaliza(estado)
    m = re.search(r"hace\s+(\d+)\s*(min|hora|h\b|dia|d\b|sem|mes|ano)", s)
    if m:
        n = int(m.group(1))
        u = m.group(2)
        if u.startswith("min") or u.startswith("hora") or u == "h":
            return 0
        if u.startswith("dia") or u == "d":
            return n
        if u.startswith("sem"):
            return n * 7
        if u.startswith("mes"):
            return n * 30
        if u.startswith("ano"):
            return n * 365
    m = re.search(r"(?:publicado|actualizado|termino)\s+el\s+(\d{1,2})\s+([a-z]{3})", s)
    if m and m.group(2) in MESES_CORTOS:
        ahora = datetime.now()
        try:
            fecha = datetime(ahora.year, MESES_CORTOS[m.group(2)], int(m.group(1)))
            if fecha > ahora:
                fecha = fecha.replace(year=ahora.year - 1)
            return (ahora - fecha).days
        except ValueError:
            return None
    return None


def normaliza(t):
    s = unicodedata.normalize("NFD", (t or "").lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    # "Collector's/Collectors" en inglés = "Coleccionista" en español
    s = re.sub(r"\bcollectors?\b", "coleccionista", s)
    return s


GENERICAS = {"nintendo", "switch", "playstation", "sony", "microsoft", "xbox",
             "juego", "juegos", "para", "con", "del", "los", "las", "the",
             "edicion", "edition", "fisica", "fisico", "nuevo", "nueva", "consola",
             "version", "standard", "estandar", "unidad", "pack"}
EDICIONES = {"coleccionista", "deluxe", "ultimate", "complete", "completa",
             "premium", "gold", "legendary", "definitiva"}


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
    # una edición coleccionista/deluxe no es el juego estándar (ni al revés)
    if (pa & EDICIONES) != (pb & EDICIONES):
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

    def _filtrar(lista):
        return [o for o in lista
                if parecido(titulo, o["titulo"])
                and _plat_compatible(plat_cand, _plataforma_oferta(o))]

    parecidas = _filtrar(ofertas)
    # si con 3 palabras no sale nada, probar con la palabra más distintiva
    # (p. ej. "Outbound Collectors Edition" -> "Outbound")
    if not parecidas and len(utiles) > 1:
        try:
            extra = buscar(utiles[0])
        except Exception:
            extra = []
        vistos = {(o.get("url"), o.get("precio")) for o in ofertas}
        for o in extra:
            clave = (o.get("url"), o.get("precio"))
            if clave not in vistos:
                ofertas.append(o)
                vistos.add(clave)
        parecidas = _filtrar(ofertas)
    activas = [o for o in parecidas if o["activa"]]
    for o in parecidas:
        o["dias"] = antiguedad_dias(o.get("estado"))
    dias_terminadas = [o["dias"] for o in parecidas
                       if not o["activa"] and o.get("dias") is not None]
    ultima_terminada_dias = min(dias_terminadas) if dias_terminadas else None

    def mismo_precio(o):
        return abs(o["precio"] - precio) <= max(0.6, precio * TOLERANCIA)

    # Regla de Chollometro: una oferta activa de hace MÁS de un mes con un
    # precio distinto ya no bloquea (se puede publicar la nueva); la misma
    # oferta al mismo precio sí es duplicado.
    def antigua_permitida(o):
        return (o.get("dias") is not None and o["dias"] > DIAS_RECIENTE
                and not mismo_precio(o))

    antiguas_permitidas = [o for o in activas if antigua_permitida(o)]
    bloqueantes = [o for o in activas if not antigua_permitida(o)]

    candidatas = sorted(bloqueantes, key=lambda o: o["precio"])
    duplicado = next((o for o in candidatas if mismo_precio(o)), None)

    # ¿la nuestra es más barata que lo que hay activo? (regla de Chollometro:
    # >5% y más de 1 € de diferencia)
    mas_barata = None
    if bloqueantes and not duplicado:
        mejor = candidatas[0]
        if (mejor["precio"] - precio) > max(1.0, mejor["precio"] * TOLERANCIA):
            mas_barata = mejor

    minimo_activo = min((o["precio"] for o in activas), default=None)
    minimo_historico = min((o["precio"] for o in parecidas), default=None)

    resumen = []
    if duplicado:
        resumen.append(f"ya publicada a {duplicado['precio']:.2f} € en "
                       f"{duplicado['tienda'] or '?'} ({duplicado['estado'] or 'activa'})")
    elif bloqueantes:
        precios = sorted({o["precio"] for o in bloqueantes})
        resumen.append("hay ofertas activas a " +
                       ", ".join(f"{p:.2f} €" for p in precios[:4]))
    elif antiguas_permitidas:
        o = antiguas_permitidas[0]
        resumen.append(f"hay una oferta activa antigua ({o['estado']}) a "
                       f"{o['precio']:.2f} € con otro precio: se puede publicar")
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
        "activas": bloqueantes[:10],
        "activas_todas": activas[:10],
        "antiguas_permitidas": antiguas_permitidas[:10],
        "ultima_terminada_dias": ultima_terminada_dias,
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
