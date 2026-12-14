# -*- coding: utf-8 -*-
"""
Prepara borradores listos para publicar en Chollometro.

Chollometro NO permite enlaces de afiliado y exige precio y tienda claros,
así que aquí se genera el texto "limpio" (enlace directo, sin tracking).

Uso:
    python chollometro.py                 # 10 borradores de mascotas
    python chollometro.py --n 5
    python chollometro.py --copiar        # copia el primero al portapapeles
"""
import argparse
import json
import re
import subprocess
from pathlib import Path

PENDING = Path(__file__).parent / "data" / "pending.json"
SALIDA = Path(__file__).parent / "data" / "chollometro.txt"

TIENDAS = {"amazon": "Amazon", "kiwoko": "Kiwoko", "tiendanimal": "Tiendanimal",
           "zooplus": "Zooplus", "mediamarkt": "MediaMarkt",
           "pccomponentes": "PcComponentes"}


def limpiar(t):
    t = re.sub(r"\s+", " ", t or "").strip()
    return re.sub(r"^(Robot aspirador|Auriculares inalámbricos|Smartwatch|"
                  r"Freidora de aire|Aspirador escoba|Aspirador sin bolsa)\s*-\s*",
                  "", t, flags=re.I)


def url_limpia(url):
    """Amazon: /dp/ASIN sin parámetros de sesión."""
    m = re.search(r"/(?:dp|gp/product)/([A-Z0-9]{10})", url or "")
    if m and "amazon." in (url or ""):
        dominio = re.match(r"https?://[^/]+", url).group(0)
        return f"{dominio}/dp/{m.group(1)}"
    return url


def eur(x):
    return f"{x:.2f}".replace(".", ",")


def titulo_chollo(d):
    """Estilo Chollometro: producto + formato + precio + tienda."""
    import detalles

    nombre = limpiar(d["titulo"])
    nombre = re.sub(r"\s*[-|]\s*$", "", nombre)

    # dejar el formato bien visible en el título
    info = detalles.analizar(d["titulo"])
    formato = d.get("formato") or info.get("formato")
    if formato and formato.lower() not in nombre.lower():
        nombre = f"{nombre} ({formato})"

    if len(nombre) > 90:
        nombre = nombre[:87].rsplit(" ", 1)[0] + "..."

    precio = eur(d["precio"])
    tienda = TIENDAS.get(d["tienda"], d["tienda"].capitalize())
    if d.get("precio_anterior"):
        antes = eur(d["precio_anterior"])
        return f"{nombre} por {precio}€ (antes {antes}€) en {tienda}"
    return f"{nombre} por {precio}€ en {tienda}"


CONSEJOS = {
    "pienso": ("Es alimento seco completo, el gasto recurrente más importante "
               "de un perro o un gato. Aprovechar una bajada para comprar varias "
               "bolsas ahorra mucho a lo largo del año, siempre que respetes la "
               "caducidad y lo guardes cerrado y en lugar seco."),
    "paté": ("Comida húmeda en formato paté, muy útil para gatos que beben poco "
             "y para mezclar con pienso seco. Una vez abierta, se conserva en "
             "nevera y conviene consumirla en 24-48 horas."),
    "comida húmeda": ("Alimento húmedo que aporta hidratación extra, algo "
                      "especialmente útil en gatos. Revisa la cantidad diaria "
                      "recomendada según el peso del animal."),
    "arena": ("La arena es un consumible de uso diario. Las aglomerantes sin "
              "perfume suelen funcionar mejor con gatos de olfato sensible y "
              "generan menos olores si se retira la suciedad a diario."),
    "snacks": ("Los snacks sirven como premio y para entrenar, pero no deben "
               "sustituir la comida principal: no más del 10% de la dieta."),
    "juguetes": ("Jugar estimula a la mascota y reduce el estrés cuando se queda "
                 "sola. Revisa que no tenga piezas pequeñas desprendibles y que "
                 "el tamaño sea adecuado."),
    "camas y descanso": ("Una cama adecuada protege las articulaciones, sobre "
                         "todo en animales mayores. Mejor con funda lavable."),
    "fuentes de agua": ("Las fuentes animan a beber, algo clave en gatos. Cambia "
                        "los filtros con regularidad para que el agua esté limpia."),
    "antiparasitarios": ("Es un producto sanitario: comprueba la edad y el peso "
                         "recomendados antes de aplicarlo y consulta con tu "
                         "veterinario si tienes dudas."),
    "higiene y cuidado": ("El cepillado regular reduce el pelo suelto en casa y "
                          "evita nudos, especialmente en razas de pelo largo."),
    "paseo y transporte": ("Para el día a día conviene revisar costuras y cierres "
                           "con frecuencia, sobre todo si el animal tira."),
    "salud y suplementos": ("Los suplementos no sustituyen una dieta equilibrada "
                            "ni el consejo veterinario."),
    "auriculares": ("Para uso diario valora el aislamiento y la comodidad; la "
                    "conexión multipunto permite alternar móvil y portátil sin "
                    "emparejar cada vez."),
    "altavoces": ("Fíjate en la potencia y la conectividad: un buen estéreo se nota "
                  "más que los vatios en la ficha."),
    "smartwatch": ("Lo que más se agradece en el día a día es la autonomía y que las "
                   "notificaciones lleguen bien desde el móvil."),
    "freidora de aire": ("Cocina más rápido que el horno en raciones pequeñas y "
                         "facilita limpiar la cesta; la capacidad marca la diferencia "
                         "si cocinas para varios."),
    "aspirador": ("La succión real y un filtro bien mantenido son lo que más se nota; "
                  "un cepillo específico ayuda a recoger pelo de mascotas."),
    "cargadores y cables": ("Conviene que tenga certificación de seguridad y carga "
                            "rápida: se nota en el uso diario."),
    "móviles y tablets": ("Revisa que el vendedor sea oficial y la garantía esté "
                          "incluida en España."),
    "informática": ("Comprueba las especificaciones exactas del modelo: en "
                    "informática es fácil confundir versiones parecidas."),
}

def precio_par(d):
    """Si la promo es 'X% en la 2ª unidad', devuelve (total_ahora, total_antes, pct_par)."""
    import re
    promo = (d.get("promo") or "").lower()
    m = re.search(r"(\d{1,2})\s*%\s*en la 2", promo)
    if not m:
        return None, None, None
    pct = int(m.group(1))
    p = d.get("precio") or 0
    if not p:
        return None, None, None
    c = int(round(p * 100))
    ahora = (c + int(c * (1 - pct / 100) + 0.5)) / 100
    antes = round(p * 2, 2)
    pct_par = round((1 - ahora / antes) * 100) if antes else None
    return ahora, antes, pct_par


def descripcion(d):
    import detalles
    tienda = TIENDAS.get(d["tienda"], d["tienda"].capitalize())
    a = detalles.analizar(d["titulo"])
    partes = []

    # detalle del producto: qué es exactamente
    if a["tipo"] and a["animal"]:
        frase = f"Se trata de {a['tipo']} para {a['animal']}"
        if a["marca"]:
            frase += f" de {a['marca']}"
        partes.append(frase + ".")
    elif a["tipo"]:
        frase = f"Se trata de {a['tipo']}"
        if a["marca"]:
            frase += f" de {a['marca']}"
        partes.append(frase + ".")
    elif a["marca"]:
        partes.append(f"Marca: {a['marca']}.")

    if a["formato"]:
        partes.append(f"Formato: {a['formato']}.")
        partes.append(f"El precio y la promoción corresponden al formato "
                      f"{a['formato']}; en la ficha hay otros tamaños con sus "
                      f"propios precios.")

    variantes = d.get("variantes") or []
    if len(variantes) > 1:
        lineas = []
        for v in variantes[:6]:
            if not v.get("precio"):
                continue
            trozo = f"{v['formato']} a {eur(v['precio'])} €"
            if v.get("promo"):
                trozo += f" ({v['promo']})"
            lineas.append(trozo)
        if lineas:
            partes.append("Precios por tamaño en la ficha: " + "; ".join(lineas) + ".")
    if a["etapa"]:
        partes.append(f"Indicado para: {', '.join(a['etapa'])}.")

    consejo = CONSEJOS.get(a["tipo"] or "")
    if consejo:
        partes.append(consejo)

    if d.get("descuento"):
        partes.append(f"Descuento del {d['descuento']}%.")
    if d.get("precio_anterior"):
        ahorro = d["precio_anterior"] - d["precio"]
        partes.append(f"Se queda en {eur(d['precio'])} € frente a "
                      f"{eur(d['precio_anterior'])} € (ahorro de {eur(ahorro)} €).")
    else:
        partes.append(f"Precio actual: {eur(d['precio'])} €.")
    partes.append(f"Vendido en {tienda}.")
    if d.get("promo"):
        partes.append(f"Promoción aplicable: {d['promo']}.")
        ahora, antes, pct_par = precio_par(d)
        if ahora and antes:
            partes.append(f"Comprando dos unidades se queda en {eur(ahora)} € "
                          f"frente a {eur(antes)} € ({pct_par}% de ahorro real).")
    if d.get("cupon"):
        partes.append(f"Cupón: {d['cupon']}.")
    if d.get("minimo_historico") and d.get("precio_minimo"):
        partes.append(f"Es el precio más bajo que hemos visto "
                      f"(mínimo anterior {d['precio_minimo']:.2f} €).")
    partes.append("Precio comprobado al publicar; puede cambiar.")
    return " ".join(partes)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--copiar", action="store_true")
    args = ap.parse_args()

    ofertas = json.loads(PENDING.read_text(encoding="utf-8"))
    cand = [d for d in ofertas
            if d.get("categoria") == "mascotas"
            and not d.get("chollometro")
            and d.get("tienda") in TIENDAS]
    cand.sort(key=lambda d: (-(d.get("descuento") or 0), d.get("precio") or 0))
    # sin duplicados del mismo producto
    vistos, unicos = set(), []
    for d in cand:
        clave = re.sub(r"\W+", "", limpiar(d["titulo"]).lower())[:60]
        if clave in vistos:
            continue
        vistos.add(clave)
        unicos.append(d)
    cand = unicos[:args.n]

    bloques = []
    for d in cand:
        bloques.append(
            f"TÍTULO: {titulo_chollo(d)}\n"
            f"TIENDA: {TIENDAS.get(d['tienda'], d['tienda'])}\n"
            f"PRECIO: {d['precio']:.2f} €"
            + (f"  (antes {d['precio_anterior']:.2f} €)" if d.get("precio_anterior") else "")
            + f"\nENLACE: {url_limpia(d['url'])}\n"
            f"DESCRIPCIÓN: {descripcion(d)}\n"
            + "-" * 70)

    texto = "\n".join(bloques)
    SALIDA.write_text(texto, encoding="utf-8")
    print(texto)
    print(f"\nGuardado en {SALIDA}")

    if args.copiar and bloques:
        primero = bloques[0].split("\nDESCRIPCIÓN:")[0]
        try:
            subprocess.run("clip", input=primero, text=True, shell=True, check=False)
            print("\n(primer borrador copiado al portapapeles)")
        except Exception:
            pass


if __name__ == "__main__":
    main()
