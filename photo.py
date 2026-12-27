#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
photo.py — « photo du jour » : l'état de TOUT le droit consolidé après les
livraisons DILA d'un jour, réduit à une racine de Merkle (feuilles v2).

Usage :
    python3 -I photo.py appliquer [--base B] [--jusqua JOUR] ARCHIVE.tar.gz [...]
    python3 -I photo.py preuve    [--base B] LEGIARTI

La racine quotidienne v1 (empreintes.py) prouve qu'un texte a été publié. La
photo prouve aussi SA PÉRIODE DE VIGUEUR telle que la DILA la donne ce jour-là :

    feuille v2 = SHA-256( "legi-ancrage/v2" \\n LEGIARTI \\n DATE_DEBUT \\n
                          DATE_FIN \\n ETAT \\n feuille_v1_hex )

L'identifiant et les dates y sont en clair : on peut les vérifier sans le
texte. DATE_FIN est exclue de la période (2999-01-01 = pas de fin connue).
Même arbre que la v1 : feuilles triées, SHA-256(gauche || droite), impair promu.

Règles d'application d'une livraison :
  - l'image complète (Freemium_…) remplace tout ;
  - une mise à jour applique D'ABORD les suppressions (liste_suppression_legi.dat
    et liste_suppression_legi_dossier.dat), PUIS les fichiers livrés. Vérifié le
    26/12/2026 sur 51 livraisons : les 332 articles à la fois supprimés et livrés
    sont tous cités dans la structure du texte livrée le même jour ;
  - la clé est l'emplacement du fichier DILA, pas le LEGIARTI : un même LEGIARTI
    peut exister à deux endroits. Si ses copies ont le même texte et la même
    période mais pas le même état, la feuille porte tous les états (« ABROGE+ABROGE_DIFF ») :
    la vigueur se juge sur les dates. Si le texte ou la période diffèrent, la photo
    ne tranche pas : une seule feuille, état « CONTRADICTOIRE », dates vides.

Sorties : photo/etat.sqlite (état courant, hors git), photos.jsonl (une ligne par jour).
"""
import argparse
import hashlib
import importlib.util
import itertools
import json
import os
import re
import sqlite3
import sys
import tarfile
import time
import xml.etree.ElementTree as ET

ICI = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("empreintes", os.path.join(ICI, "empreintes.py"))
empreintes = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(empreintes)

BASE = os.path.join(ICI, "photo", "etat.sqlite")
PHOTOS = os.path.join(ICI, "photos.jsonl")
CONTRADICTOIRE = "CONTRADICTOIRE"
RE_HORODATE = re.compile(r"(\d{8}-\d{6})\.tar\.gz$")
ALGO = ("sha256 ; feuille = sha256('legi-ancrage/v2\\n'+LEGIARTI+'\\n'+DATE_DEBUT+'\\n'+DATE_FIN+'\\n'+ETAT+'\\n'+feuille_v1_hex) ; "
        "feuilles triées par empreinte ; nœud = sha256(gauche||droite) ; impair promu")


def journal(s):
    print(s, file=sys.stderr, flush=True)


def horodate(archive):
    m = RE_HORODATE.search(os.path.basename(archive))
    if not m:
        raise SystemExit(f"nom d'archive sans date AAAAMMJJ-HHMMSS : {archive}")
    return m.group(1)


def emplacement(nom):
    """Chemin DILA sans dossier d'archive, ni « legi/ », ni extension."""
    nom = re.sub(r"^\d{8}-\d{6}/", "", nom.strip())
    nom = re.sub(r"^legi/", "", nom)
    return re.sub(r"\.xml$", "", nom).rstrip("/")


def feuille_v2(ident, debut, fin, etat, v1):
    return hashlib.sha256(
        "\n".join(("legi-ancrage/v2", ident, debut, fin, etat, v1)).encode("utf-8")).digest()


def ouvrir(base):
    os.makedirs(os.path.dirname(os.path.abspath(base)), exist_ok=True)
    db = sqlite3.connect(base)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS version (
            chemin TEXT PRIMARY KEY, id TEXT NOT NULL, debut TEXT NOT NULL,
            fin TEXT NOT NULL, etat TEXT NOT NULL, v1 TEXT NOT NULL) WITHOUT ROWID;
        CREATE INDEX IF NOT EXISTS version_id ON version (id);
        CREATE TABLE IF NOT EXISTS livraison (horodate TEXT PRIMARY KEY, archive TEXT NOT NULL);
    """)
    return db


def lire_archive(chemin):
    """Lit l'archive en flux : (suppressions de fichiers, de dossiers, versions livrées)."""
    fichiers, dossiers, versions = [], [], []
    with tarfile.open(chemin, mode="r|gz") as tar:
        for m in tar:
            if not m.isfile():
                continue
            base = os.path.basename(m.name)
            if base == "liste_suppression_legi.dat":
                lignes = tar.extractfile(m).read().decode("utf-8").split("\n")
                fichiers += [emplacement(l) for l in lignes if "/article/" in l]
            elif base == "liste_suppression_legi_dossier.dat":
                lignes = tar.extractfile(m).read().decode("utf-8").split("\n")
                dossiers += [emplacement(re.sub(r"\s+D$", "", l.strip())) for l in lignes if l.strip()]
            elif "/article/" in m.name and base.endswith(".xml"):
                try:
                    a = empreintes.lire_article(tar.extractfile(m).read())
                except ET.ParseError:
                    raise SystemExit(f"XML illisible : {m.name} ({chemin}) ; la photo serait fausse, arrêt")
                if a is None:
                    continue
                v1 = empreintes.empreinte_feuille(a["id"], a["debut"], a["texte"])
                versions.append((emplacement(m.name), a["id"], a["debut"], a["fin"], a["etat"], v1))
    return fichiers, dossiers, versions


def appliquer(db, archive):
    h = horodate(archive)
    if db.execute("SELECT 1 FROM livraison WHERE horodate = ?", (h,)).fetchone():
        return False
    derniere = db.execute("SELECT max(horodate) FROM livraison").fetchone()[0]
    complete = os.path.basename(archive).startswith("Freemium_")
    if derniere is None and not complete:
        raise SystemExit("la première livraison doit être l'image complète (Freemium_…)")
    if derniere and h < derniere:
        raise SystemExit(f"{archive} est plus ancienne que {derniere} : refaire la base depuis l'image complète")
    t0 = time.time()
    fichiers, dossiers, versions = lire_archive(archive)
    n_sup = 0
    with db:  # tout ou rien
        if complete:
            db.execute("DELETE FROM version")
        for c in fichiers:
            n_sup += db.execute("DELETE FROM version WHERE chemin = ?", (c,)).rowcount
        for c in dossiers:  # « 0 » suit « / » : bornes exactes du dossier, sans caractère spécial
            n_sup += db.execute("DELETE FROM version WHERE chemin >= ? AND chemin < ?", (c + "/", c + "0")).rowcount
        db.executemany("INSERT OR REPLACE INTO version VALUES (?,?,?,?,?,?)", versions)
        db.execute("INSERT INTO livraison VALUES (?,?)", (h, os.path.basename(archive)))
    journal(f"{os.path.basename(archive)} : {n_sup} supprimées, {len(versions)} livrées, {time.time()-t0:.1f} s")
    return True


def lignes_photo(db):
    """Une ligne par feuille : (LEGIARTI, début, fin, état, v1). Contradictions regroupées."""
    q = db.execute("SELECT DISTINCT id, debut, fin, etat, v1 FROM version ORDER BY id, debut, fin, etat, v1")
    for ident, copies in itertools.groupby(q, key=lambda r: r[0]):
        copies = list(copies)
        if len(copies) == 1:
            yield copies[0]
        elif len({(c[1], c[2], c[4]) for c in copies}) == 1:  # même période, même texte
            _, debut, fin, _, v1 = copies[0]
            yield (ident, debut, fin, "+".join(sorted({c[3] for c in copies if c[3]})), v1)
        else:
            melange = hashlib.sha256("\n".join("|".join(c[1:]) for c in copies).encode("utf-8")).hexdigest()
            yield (ident, "", "", CONTRADICTOIRE, melange)


def photographier(db, jour):
    t0 = time.time()
    feuilles, contradictoires = [], 0
    for r in lignes_photo(db):
        contradictoires += r[3] == CONTRADICTOIRE
        feuilles.append(feuille_v2(*r))
    feuilles.sort()
    racine = empreintes.racine_merkle(feuilles).hex()
    livraisons = [a for (a,) in db.execute("SELECT archive FROM livraison ORDER BY horodate")]
    journal(f"photo du {jour} : {len(feuilles)} feuilles, {contradictoires} contradictoires, racine {racine}, {time.time()-t0:.1f} s")
    return {"jour": jour, "racine": racine, "feuilles": len(feuilles), "contradictoires": contradictoires,
            "derniere_livraison": livraisons[-1], "livraisons": len(livraisons), "algo": ALGO}


def lire_photos(chemin):
    if not os.path.exists(chemin):
        return {}
    with open(chemin, encoding="utf-8") as f:
        return {p["jour"]: p for p in (json.loads(l) for l in f if l.strip())}


def ecrire_photos(chemin, photos):
    tmp = chemin + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        for jour in sorted(photos):
            f.write(json.dumps(photos[jour], ensure_ascii=False) + "\n")
    os.replace(tmp, chemin)


def cmd_appliquer(a):
    db = ouvrir(a.base)
    archives = sorted(a.archives, key=horodate)
    if a.jusqua:
        archives = [x for x in archives if empreintes.jour_de_livraison(x) <= a.jusqua]
    photos = lire_photos(a.photos)
    for jour, du_jour in itertools.groupby(archives, key=empreintes.jour_de_livraison):
        change = [appliquer(db, x) for x in du_jour]
        # Une photo déjà appliquée mais jamais écrite (coupure) est refaite si c'est la dernière.
        dernier = empreintes.jour_de_livraison(db.execute("SELECT archive FROM livraison ORDER BY horodate DESC LIMIT 1").fetchone()[0])
        if any(change) or (jour not in photos and jour == dernier):
            photos[jour] = photographier(db, jour)
            ecrire_photos(a.photos, photos)


def chemin_merkle(feuilles, rang):
    """Hashs voisins, de la feuille à la racine (les nœuds promus n'ajoutent rien)."""
    preuve, niveau = [], feuilles
    while len(niveau) > 1:
        voisin = rang ^ 1
        if voisin < len(niveau):
            preuve.append(niveau[voisin])
        suivant = [hashlib.sha256(niveau[i] + niveau[i + 1]).digest() for i in range(0, len(niveau) - 1, 2)]
        if len(niveau) % 2:
            suivant.append(niveau[-1])
        niveau, rang = suivant, rang // 2
    return preuve, niveau[0]


def cmd_preuve(a):
    db = ouvrir(a.base)
    ligne, feuilles = None, []
    for r in lignes_photo(db):
        if r[0] == a.legiarti:
            ligne = r
        feuilles.append(feuille_v2(*r))
    if ligne is None:
        raise SystemExit(f"{a.legiarti} : absent de la photo")
    feuilles.sort()
    f = feuille_v2(*ligne)
    rang = feuilles.index(f)
    preuve, racine = chemin_merkle(feuilles, rang)
    jour = empreintes.jour_de_livraison(db.execute("SELECT archive FROM livraison ORDER BY horodate DESC LIMIT 1").fetchone()[0])
    publiee = lire_photos(a.photos).get(jour, {}).get("racine")
    if publiee != racine.hex():
        raise SystemExit(f"racine recalculée {racine.hex()} différente de photos.jsonl ({publiee}) pour {jour}")
    print(json.dumps({"jour": jour, "legiarti": ligne[0], "debut": ligne[1], "fin": ligne[2], "etat": ligne[3],
                      "feuille_v1": ligne[4], "feuille": f.hex(), "rang": rang, "feuilles": len(feuilles),
                      "preuve": [x.hex() for x in preuve], "racine": racine.hex()}, ensure_ascii=False, indent=1))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="commande", required=True)
    x = s.add_parser("appliquer"); x.add_argument("archives", nargs="+"); x.add_argument("--jusqua")
    y = s.add_parser("preuve"); y.add_argument("legiarti")
    for q in (x, y):
        q.add_argument("--base", default=BASE)
        q.add_argument("--photos", default=PHOTOS)
    a = p.parse_args()
    (cmd_appliquer if a.commande == "appliquer" else cmd_preuve)(a)


if __name__ == "__main__":
    main()
