# -*- coding: utf-8 -*-
"""
Extrae detalles útiles del título de un producto para enriquecer
las descripciones: tipo de producto, animal, formato y marca.
"""
import re
import unicodedata

MARCAS = [
    "royal canin", "hill's", "hills", "purina", "pro plan", "advance", "eukanuba",
    "true origins", "nath", "acana", "orijen", "taste of the wild", "iams",
    "ultima", "criadores", "arquivet", "trixie", "kong", "catit", "sanicat",
    "biokat's", "felix", "gourmet", "whiskas", "sheba", "friskies", "pedigree",
    "dogfy", "edgard & cooper", "nature's variety", "natures variety", "dibaq",
    "forpets", "avantis", "bosch", "lenda", "frontline", "frontpro", "seresto",
    "scalibor", "feelneedy", "petkit", "feandrea", "nobleza", "stuzzy", "applaws",
    "vitakraft", "snackomio", "rosewood", "chewies", "inaba", "cat's best",
    "zooplus", "nova clean", "menforsan", "zotal", "animigo",
]

TIPOS = [
    ("pate", ["pate", "paté", "mousse", "tarrina", "fondant", "tartelette",
              "terrina", "pate"], "paté"),
    ("humeda", ["lata", "latas", "sobre", "sobres", "comida humeda",
                "comida húmeda", "salsa", "gelatina"], "comida húmeda"),
    ("pienso", ["pienso", "alimento seco", "comida seca", "croquetas"], "pienso"),
    ("arena", ["arena", "lecho", "arenero"], "arena"),
    ("snack", ["snack", "golosina", "chuche", "premio", "galleta", "hueso",
               "masticable", "barrita"], "snacks"),
    ("juguete", ["juguete", "pelota", "mordedor", "rascador", "cuerda"], "juguetes"),
    ("cama", ["cama", "cojin", "cojín", "colchoneta"], "camas y descanso"),
    ("fuente", ["fuente", "bebedero"], "fuentes de agua"),
    ("comedero", ["comedero", "arenero automatico", "arenero automático"], "comederos"),
    ("antiparasitario", ["antiparasit", "pipeta", "collar", "pulga", "garrapata",
                         "desparasit", "vermifugo", "vermífugo"], "antiparasitarios"),
    ("higiene", ["cepillo", "furminator", "cortaunas", "champu", "champú",
                 "toallitas"], "higiene y cuidado"),
    ("paseo", ["arnes", "arnés", "correa", "transportin", "transportín"], "paseo y transporte"),
    ("salud", ["vitamina", "suplemento", "condroprotector", "probiótico",
               "probiótico", "calmante"], "salud y suplementos"),
    # --- tecnología (categoría general) ---
    ("auriculares", ["auricular", "auriculares", "cascos", "earbuds", "airpods",
                     "buds", "headset"], "auriculares"),
    ("altavoz", ["altavoz", "speaker", "barra de sonido"], "altavoces"),
    ("smartwatch", ["smartwatch", "reloj inteligente", "pulsera de actividad",
                    "band"], "smartwatch"),
    ("freidora", ["freidora", "airfryer", "air fryer"], "freidora de aire"),
    ("aspirador", ["aspirador", "robot aspirador", "fregasuelos", "escoba"],
     "aspirador"),
    ("cargador", ["cargador", "powerbank", "power bank", "cable usb"],
     "cargadores y cables"),
    ("movil", ["movil", "móvil", "smartphone", "tablet"], "móviles y tablets"),
    ("informatica", ["monitor", "teclado", "raton", "ratón", "ssd", "disco duro"],
     "informática"),
]

ANIMALES = [
    (["perro", "perros", "perra", "cachorro", "cachorros", "puppy", "canine",
      "canino", "dog"], "perros"),
    (["gato", "gatos", "gata", "gatito", "gatitos", "kitten", "feline",
      "felino", "cat"], "gatos"),
    (["hamster", "hámster", "roedor", "conejo", "cobaya"], "roedores"),
    (["pajaro", "pájaro", "periquito", "loro", "canario"], "pájaros"),
    (["pez", "peces", "acuario", "pecera"], "peces"),
    (["caballo", "caballos", "equino"], "caballos"),
]

ETAPAS = [
    (["cachorro", "cachorros", "puppy", "junior", "kitten", "gatito"], "cachorro"),
    (["senior", "mayor", "aging", "ageing"], "senior"),
    (["sterilised", "esterilizado", "castrado"], "esterilizado"),
    (["light", "weight control", "obesity", "satiety", "reduc"], "control de peso"),
    (["hypoallergenic", "hipoalergen", "sensitive", "sensitiv"], "digestión sensible"),
    (["veterinary", "prescription", "dietetic", "veterinario"], "gama veterinaria"),
    (["mini", "pequeñ", "small", "toy"], "tamaño pequeño"),
    (["maxi", "grande", "large", "medium"], "tamaño grande"),
]


def _norm(s):
    s = unicodedata.normalize("NFD", (s or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _formato(titulo):
    """Busca pesos, volúmenes y packs: '2,5 kg', '12 x 85 g', '4 uds'."""
    def fmt(x):
        return x.replace(".", ",")

    t = titulo
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*kg", t, re.I)
    if m:
        return f"{fmt(m.group(1))} kg"
    m = re.search(r"(\d+)\s*x\s*(\d+(?:[.,]\d+)?)\s*(g|gr|ml)\b", t, re.I)
    if m:
        return f"{m.group(1)} x {fmt(m.group(2))} {m.group(3).lower()}"
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(g|gr|ml|l)\b", t, re.I)
    if m:
        return f"{fmt(m.group(1))} {m.group(2).lower()}"
    m = re.search(r"(\d+)\s*(uds?|unidades|piezas|pcs)\b", t, re.I)
    if m:
        return f"{m.group(1)} unidades"
    return None


def analizar(titulo):
    """Devuelve dict con marca, tipo, animal, etapa, formato y una línea resumen."""
    t_norm = _norm(titulo)

    marca = None
    for m in MARCAS:
        if _norm(m) in t_norm:
            marca = m.title().replace("'S", "'s")
            break
    if not marca:
        # primera palabra si parece nombre propio
        primera = (titulo or "").strip().split(" ")[0]
        if primera and primera[0].isupper() and len(primera) > 2 and \
                _norm(primera) not in ("pienso", "arena", "comida", "snack",
                                       "juguete", "cama", "fuente", "pack"):
            marca = primera.strip(",")

    tipo = None
    for _clave, claves, nombre in TIPOS:
        if any(_norm(k) in t_norm for k in claves):
            tipo = nombre
            break

    animal = None
    for claves, nombre in ANIMALES:
        if any(_norm(k) in t_norm for k in claves):
            animal = nombre
            break

    etapas = [nombre for claves, nombre in ETAPAS
              if any(_norm(k) in t_norm for k in claves)]

    formato = _formato(titulo)

    partes = []
    if tipo:
        partes.append(tipo)
    if animal:
        partes[-1:] = [f"{tipo} para {animal}" if tipo else animal]
    detalle = " · ".join(x for x in [", ".join(partes) if partes else None,
                                     formato, marca] if x)

    return {
        "marca": marca,
        "tipo": tipo,
        "animal": animal,
        "etapa": etapas[:2],
        "formato": formato,
        "resumen": detalle or None,
    }


if __name__ == "__main__":
    pruebas = [
        "Gourmet Gold Tartelette Varios Sabores lata para gatos",
        "True Origins Wild Adult Pacific Salmón pienso para perros",
        "Purina ONE comida húmeda gato Adulto Esterilizado Salmón 48x85g",
        "Catit Go Natural! Arena Guisantes, Aroma Vainilla 5.6 kg",
        "Royal Canin Maxi Adult pienso para perros",
        "FEELNEEDY Fuente para Gatos Sin Cable con Sensor 3.5L",
    ]
    for p in pruebas:
        a = analizar(p)
        print(f"{p[:55]:55} -> {a['resumen']}")
