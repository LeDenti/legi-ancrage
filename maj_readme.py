#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
maj_readme.py — régénère dans README.md les deux tableaux qui vivent :
  - « Livraison DILA » (taille, versions, articles) depuis mesures.json ;
  - « Jour (livraison DILA) » (racine, transaction) depuis racines.jsonl et
    ancrages.jsonl (pour un jour ancré plusieurs fois, la dernière ligne).
Le reste du README n'est pas touché.
"""
import json
import os
import re

ICI = os.path.dirname(os.path.abspath(__file__))


def n(x):
    return f"{x:,}".replace(",", " ")


def lire_jsonl(chemin):
    if not os.path.exists(chemin):
        return []
    with open(chemin, "r", encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def remplace_tableau(texte, entete, lignes):
    """Remplace le bloc de tableau qui commence par `entete` (ligne exacte)."""
    debut = texte.index(entete)
    fin = debut
    for ligne in texte[debut:].splitlines(keepends=True):
        if not ligne.startswith("|"):
            break
        fin += len(ligne)
    return texte[:debut] + "\n".join(lignes) + "\n" + texte[fin:]


def main():
    chemin = os.path.join(ICI, "README.md")
    with open(chemin, "r", encoding="utf-8") as f:
        texte = f.read()

    with open(os.path.join(ICI, "mesures.json"), "r", encoding="utf-8") as f:
        archives = json.load(f)["archives"]
    cle = lambda nom: (0 if nom.startswith("Freemium") else 1, re.search(r"\d{8}-\d{6}", nom).group(0))
    t1 = ["| Livraison DILA | Taille | Versions d'articles | Articles distincts | Versions de textes |",
          "|---|---:|---:|---:|---:|"]
    for nom in sorted(archives, key=cle):
        m = archives[nom]
        genre = "Freeze" if nom.startswith("Freemium") else "Mise à jour"
        gras = "**" if nom.startswith("Freemium") else ""
        t1.append(f"| {genre} `{nom.replace('.tar.gz', '')}` | {n(m['octets'])} o | {gras}{n(m['versions'])}{gras} | "
                  f"{gras}{n(m['articles_distincts'])}{gras} | {n(m['textes_versions'])} |")
    texte = remplace_tableau(texte, t1[0], t1)

    racines = {r["jour"]: r for r in lire_jsonl(os.path.join(ICI, "racines.jsonl"))}
    derniers = {}
    for a in lire_jsonl(os.path.join(ICI, "ancrages.jsonl")):
        derniers[a["jour"]] = a
    t2 = ["| Jour (livraison DILA) | Feuilles | Racine de Merkle | Transaction testnet | Ledger | Clos le |",
          "|---|---:|---|---|---:|---|"]
    for jour in sorted(derniers):
        a = derniers[jour]
        arch = " + ".join(x.replace(".tar.gz", "") for x in racines.get(jour, {}).get("archives", []))
        t2.append(f"| {jour} ({arch}) | {n(a['feuilles'])} | `{a['racine']}` | `{a['tx']}` | {a['ledger_index']} | {a['date_ledger']} |")
    texte = remplace_tableau(texte, t2[0], t2)

    with open(chemin, "w", encoding="utf-8") as f:
        f.write(texte)
    print(f"README : {len(archives)} livraisons, {len(derniers)} jours ancrés")


if __name__ == "__main__":
    main()
