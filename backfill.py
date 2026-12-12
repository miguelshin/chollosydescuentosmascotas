# -*- coding: utf-8 -*-
"""Rellena la tabla de publicaciones con las ofertas ya marcadas como publicadas."""
import json
from pathlib import Path

import db

ofertas = json.loads(Path("data/pending.json").read_text(encoding="utf-8"))
n = 0
for d in ofertas:
    if d.get("publicada"):
        db.registrar_publicacion(d, "nicho" if d.get("canal") == "nicho" else "general")
        n += 1
print(f"Publicaciones registradas: {n}")
db.stats()
