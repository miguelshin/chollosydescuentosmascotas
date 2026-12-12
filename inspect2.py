# -*- coding: utf-8 -*-
"""Detalle de los JSON-LD de kiwoko, tiendanimal y zooplus."""
import json
from bs4 import BeautifulSoup

def load(name):
    with open(f"data/samples/{name}.html", encoding="utf-8") as f:
        soup = BeautifulSoup(f.read(), "html.parser")
    out = []
    for b in soup.find_all("script", type="application/ld+json"):
        try:
            out.append(json.loads(b.string or ""))
        except Exception:
            pass
    return out

def show(obj, depth=0, max_depth=3):
    if depth > max_depth:
        return
    if isinstance(obj, dict):
        t = obj.get("@type") or obj.get("type")
        if t in ("Product", "ListItem", "Offer"):
            name = obj.get("name") or (obj.get("item") or {}).get("name")
            price = obj.get("price") or obj.get("offers") or (obj.get("item") or {}).get("offers")
            url = obj.get("url") or (obj.get("item") or {}).get("url")
            print(f"{'  '*depth}[{t}] {str(name)[:65]} | {price} | {str(url)[:60]}")
        for v in obj.values():
            show(v, depth + 1, max_depth)
    elif isinstance(obj, list):
        for v in obj[:5]:
            show(v, depth, max_depth)

for name in ["kiwoko", "tiendanimal", "zooplus"]:
    print(f"\n===== {name} =====")
    for block in load(name):
        show(block)
