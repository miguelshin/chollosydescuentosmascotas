# -*- coding: utf-8 -*-
"""
Convierte la URL de producto en un enlace de afiliado.

Redes y formatos:
  - Amazon Asociados : añade ?tag=TU_TAG
  - Awin             : https://www.awin1.com/cread.php?awinmid=MERCHANT&awinaffid=TU_ID&ued=URL
  - Tradedoubler     : https://clk.tradedoubler.com/click?p=PROGRAMA&a=TU_ID&url=URL

Los IDs se configuran en config.yaml -> afiliados.
"""
from urllib.parse import quote, urlencode, urlsplit, urlunsplit


def _con_parametros(url, **params):
    partes = urlsplit(url)
    query = dict()
    for trozo in (partes.query or "").split("&"):
        if "=" in trozo:
            k, v = trozo.split("=", 1)
            query[k] = v
    query.update({k: str(v) for k, v in params.items() if v})
    return urlunsplit((partes.scheme, partes.netloc, partes.path,
                       urlencode(query), partes.fragment))


def amazon(url, tag):
    if not tag:
        return url
    return _con_parametros(url, tag=tag)


def awin(url, merchant_id, publisher_id):
    if not (merchant_id and publisher_id):
        return url
    return ("https://www.awin1.com/cread.php"
            f"?awinmid={merchant_id}&awinaffid={publisher_id}"
            f"&ued={quote(url, safe='')}")


def tradedoubler(url, programa_id, publisher_id):
    if not (programa_id and publisher_id):
        return url
    return ("https://clk.tradedoubler.com/click"
            f"?p={programa_id}&a={publisher_id}"
            f"&url={quote(url, safe='')}")


def con_afiliado(oferta, afiliados):
    """Devuelve la URL con seguimiento según la tienda de la oferta."""
    url = oferta.get("url") or ""
    if not url or not afiliados:
        return url
    tienda = (oferta.get("tienda") or "").lower()
    if tienda == "amazon":
        return amazon(url, afiliados.get("amazon_tag"))

    if tienda in ("pccomponentes", "fnac", "leroymerlin", "elcorteingles",
                  "carrefour", "medpets", "dogfydiet", "zooplus", "petolo"):
        merchants = afiliados.get("awin_merchants") or {}
        return awin(url, merchants.get(tienda), afiliados.get("awin_publisher_id"))

    if tienda in ("kiwoko", "tiendanimal", "mediamarkt"):
        if not afiliados.get("tradedoubler_activo"):
            return url   # solicitud pendiente: mejor enlace directo que una página de error
        programas = afiliados.get("tradedoubler_programas") or {}
        return tradedoubler(url, programas.get(tienda),
                            afiliados.get("tradedoubler_publisher_id"))

    return url


if __name__ == "__main__":
    prueba = {"tienda": "amazon", "url": "https://www.amazon.es/dp/X?th=1"}
    print(con_afiliado(prueba, {"amazon_tag": "micanal-21"}))
    prueba = {"tienda": "kiwoko", "url": "https://www.kiwoko.com/producto/ABC.html"}
    print(con_afiliado(prueba, {"tradedoubler_publisher_id": "123456",
                                "tradedoubler_programas": {"kiwoko": 231187}}))
