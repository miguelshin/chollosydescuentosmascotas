# -*- coding: utf-8 -*-
"""Extrae y resume los bloques JSON-LD de las muestras."""
import json
import re
from bs4 import BeautifulSoup

for name in ["kiwoko", "tiendanimal", "mediamarkt", "zooplus"]:
    try:
        with open(f"data/samples/{name}.html", encoding="utf-8") as f:
            soup = BeautifulSoup(f.read(), "html.parser")
    except FileNotFoundError:
        print(f"== {name}: sin muestra ==")
        continue
    blocks = soup.find_all("script", type="application/ld+json")
    print(f"== {name}: {len(blocks)} bloques JSON-LD ==")
    for b in blocks[:3]:
        try:
            data = json.loads(b.string or "")
        except Exception as e:
            print("   (JSON inválido)", str(e)[:60])
            continue
        items = data if isinstance(data, list) else [data]
        for it in items[:2]:
            if not isinstance(it, dict):
                continue
            t = it.get("@type", "?")
            keys = list(it.keys())[:12]
            print(f"   type={t} keys={keys}")
            if t in ("Product", "ItemList"):
                # muestra el primer producto con precio
                sample = it
                if t == "ItemList" and it.get("itemListElement"):
                    sample = it["itemListElement"][0].get("item", {})
                print(f"     nombre={str(sample.get('name'))[:70]}")
                print(f"     precio={sample.get('offers')}")
