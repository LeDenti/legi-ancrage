#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
empreintes.py — empreintes SHA-256 des versions d'articles LEGI et arbre de
Merkle par jour de publication DILA.

Usage :
    python3 -I empreintes.py [--sortie DOSSIER] ARCHIVE.tar.gz [ARCHIVE2.tar.gz ...]

Pour chaque fichier LEGIARTI*.xml (une version d'un article), la feuille vaut :
    SHA-256( "legi-ancrage/v1" \\n LEGIARTI \\n DATE_DEBUT \\n texte_normalisé )
Le texte normalisé est le contenu de BLOC_TEXTUEL/CONTENU : balises retirées
(chaque frontière de balise devient une espace), Unicode NFC, blancs réduits à
une espace, bords rognés.

Le jour de publication est celui de la livraison DILA, lu dans le nom de
l'archive (Freemium_legi_global_AAAAMMJJ-… ou LEGI_AAAAMMJJ-…). Toutes les
feuilles d'un même jour sont triées par empreinte, dédoublonnées, puis réduites
en un arbre de Merkle (nœud = SHA-256(gauche || droite), nœud impair promu
tel quel au niveau supérieur).

Sorties (dans --sortie, par défaut le dossier du script) :
    feuilles/<jour>.tsv   empreinte, LEGIARTI, début, fin, état, archive, chemin, titre
    racines.jsonl         une ligne par jour : jour, racine, feuilles, archives
    mesures.json          comptages (versions, articles distincts, états, dates)

Les archives sont lues en flux, jamais extraites sur le disque.
"""
import argparse
import hashlib
import io
import json
import os
import re
import sys
import tarfile
import time
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

PREFIXE_FEUILLE = b"legi-ancrage/v1\n"
RE_JOUR = re.compile(r"(\d{4})(\d{2})(\d{2})-\d{6}")
RE_BLANCS = re.compile(r"\s+")


def jour_de_livraison(nom_archive):
    m = RE_JOUR.search(os.path.basename(nom_archive))
    if not m:
        raise SystemExit(f"nom d'archive sans date AAAAMMJJ-HHMMSS : {nom_archive}")
    return "%s-%s-%s" % m.groups()


def texte_brut(elem, parts):
    """Texte d'un élément : chaque frontière de balise devient une espace."""
    if elem.text:
        parts.append(elem.text)
    for enfant in elem:
        parts.append(" ")
        texte_brut(enfant, parts)
        parts.append(" ")
        if enfant.tail:
            parts.append(enfant.tail)


def normalise(texte):
    texte = unicodedata.normalize("NFC", texte)
    return RE_BLANCS.sub(" ", texte).strip()


def texte_normalise_du_contenu(contenu):
    parts = []
    if contenu is not None:
        texte_brut(contenu, parts)
    return normalise("".join(parts))


def empreinte_feuille(legiarti, date_debut, texte_norm):
    h = hashlib.sha256()
    h.update(PREFIXE_FEUILLE)
    h.update(legiarti.encode("utf-8"))
    h.update(b"\n")
    h.update(date_debut.encode("utf-8"))
    h.update(b"\n")
    h.update(texte_norm.encode("utf-8"))
    return h.hexdigest()


def lire_article(donnees_xml):
    """Retourne un dict (id, debut, fin, etat, num, texte, versions, titre) ou None."""
    racine = ET.fromstring(donnees_xml)
    if racine.tag != "ARTICLE":
        return None
    meta = racine.find("META")
    commun = meta.find("META_COMMUN") if meta is not None else None
    art = meta.find("META_SPEC/META_ARTICLE") if meta is not None else None
    if commun is None or art is None:
        return None
    ident = (commun.findtext("ID") or "").strip()
    debut = (art.findtext("DATE_DEBUT") or "").strip()
    fin = (art.findtext("DATE_FIN") or "").strip()
    etat = (art.findtext("ETAT") or "").strip()
    num = (art.findtext("NUM") or "").strip()
    if not ident.startswith("LEGIARTI") or not debut:
        return None
    texte = texte_normalise_du_contenu(racine.find("BLOC_TEXTUEL/CONTENU"))
    versions = sorted(
        (lien.get("id") or "")
        for lien in racine.iterfind("VERSIONS/VERSION/LIEN_ART")
        if (lien.get("id") or "").startswith("LEGIARTI")
    )
    titre = ""
    for t in racine.iterfind("CONTEXTE/TEXTE/TITRE_TXT"):
        if (t.get("id_txt") or "").startswith("LEGITEXT"):
            titre = (t.text or "").strip()
    if not titre:
        t = racine.find("CONTEXTE/TEXTE/TITRE_TXT")
        titre = (t.text or "").strip() if t is not None else ""
    return {
        "id": ident, "debut": debut, "fin": fin, "etat": etat, "num": num,
        "texte": texte, "versions": versions, "titre": titre,
    }


def nettoie_champ(s, longueur=90):
    s = s.replace("\t", " ").replace("\n", " ").replace("\r", " ")
    return s[:longueur]


def parcourir_archive(chemin, ecrivains, mesures, articles_vus, journal):
    """Lit une archive tar.gz en flux ; écrit une ligne brute par version d'article."""
    jour = jour_de_livraison(chemin)
    base = os.path.basename(chemin)
    m = mesures[base]
    m["jour"] = jour
    m["octets"] = os.path.getsize(chemin)
    t0 = time.time()
    n_membres = 0
    with tarfile.open(chemin, mode="r|gz") as tar:
        for membre in tar:
            n_membres += 1
            if n_membres % 200000 == 0:
                journal(f"  {base} : {n_membres} membres, {m['versions']} versions, {int(time.time()-t0)} s")
            nom = membre.name
            if not membre.isfile() or not nom.endswith(".xml"):
                continue
            if "/texte/version/" in nom:
                m["textes_versions"] += 1
                continue
            if "/article/" not in nom:
                continue
            f = tar.extractfile(membre)
            if f is None:
                continue
            try:
                art = lire_article(f.read())
            except ET.ParseError:
                m["xml_illisibles"] += 1
                continue
            if art is None:
                m["fichiers_article_ignores"] += 1
                continue
            m["versions"] += 1
            m["etats"][art["etat"] or "?"] += 1
            if art["fin"] == "2999-01-01":
                m["versions_sans_fin"] += 1
            if art["texte"] == "":
                m["versions_sans_texte"] += 1
            d = art["debut"]
            if m["debut_min"] is None or d < m["debut_min"]:
                m["debut_min"] = d
            if m["debut_max"] is None or d > m["debut_max"]:
                m["debut_max"] = d
            cle_article = art["versions"][0] if art["versions"] else art["id"]
            articles_vus[base].add(cle_article)
            # chemin sans le dossier de tête (AAAAMMJJ-HHMMSS/)
            chemin_membre = nom.split("/", 1)[1] if "/" in nom else nom
            h = empreinte_feuille(art["id"], art["debut"], art["texte"])
            ecrivains[jour].write("\t".join([
                h, art["id"], art["debut"], art["fin"], art["etat"], base,
                chemin_membre, nettoie_champ(art["titre"]),
            ]) + "\n")
    m["membres_tar"] = n_membres
    m["articles_distincts"] = len(articles_vus[base])
    m["secondes"] = round(time.time() - t0, 1)
    journal(f"{base} : {m['versions']} versions, {m['articles_distincts']} articles distincts, {m['secondes']} s")


def racine_merkle(feuilles):
    """feuilles : liste de bytes (32 octets). Retourne la racine (bytes)."""
    if not feuilles:
        return hashlib.sha256(b"").digest()
    niveau = feuilles
    while len(niveau) > 1:
        suivant = []
        for i in range(0, len(niveau) - 1, 2):
            suivant.append(hashlib.sha256(niveau[i] + niveau[i + 1]).digest())
        if len(niveau) % 2 == 1:
            suivant.append(niveau[-1])
        niveau = suivant
    return niveau[0]


def construire_jour(jour, brut, dossier_feuilles, journal):
    """Trie, dédoublonne, écrit feuilles/<jour>.tsv, renvoie (racine_hex, n, archives)."""
    lignes = {}
    archives = set()
    with open(brut, "r", encoding="utf-8") as f:
        for ligne in f:
            ligne = ligne.rstrip("\n")
            if not ligne:
                continue
            h = ligne.split("\t", 1)[0]
            archives.add(ligne.split("\t")[5])
            if h not in lignes:
                lignes[h] = ligne
    empreintes = sorted(lignes)
    chemin = os.path.join(dossier_feuilles, f"{jour}.tsv")
    with open(chemin, "w", encoding="utf-8") as f:
        f.write("# empreinte\tLEGIARTI\tdate_debut\tdate_fin\tetat\tarchive\tchemin\ttitre\n")
        for h in empreintes:
            f.write(lignes[h] + "\n")
    racine = racine_merkle([bytes.fromhex(h) for h in empreintes])
    journal(f"{jour} : {len(empreintes)} feuilles, racine {racine.hex()}")
    return racine.hex(), len(empreintes), sorted(archives)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("archives", nargs="+", help="archives LEGI .tar.gz (freeze et/ou mises à jour)")
    p.add_argument("--sortie", default=os.path.dirname(os.path.abspath(__file__)),
                   help="dossier de sortie (feuilles/, racines.jsonl, mesures.json)")
    a = p.parse_args()

    dossier_feuilles = os.path.join(a.sortie, "feuilles")
    os.makedirs(dossier_feuilles, exist_ok=True)
    journal = lambda s: print(s, file=sys.stderr, flush=True)

    mesures = defaultdict(lambda: {
        "versions": 0, "articles_distincts": 0, "textes_versions": 0,
        "versions_sans_fin": 0, "versions_sans_texte": 0, "xml_illisibles": 0,
        "fichiers_article_ignores": 0, "etats": Counter(), "debut_min": None, "debut_max": None,
    })
    articles_vus = defaultdict(set)
    ecrivains = {}
    bruts = {}
    try:
        for chemin in a.archives:
            jour = jour_de_livraison(chemin)
            if jour not in ecrivains:
                bruts[jour] = os.path.join(dossier_feuilles, f"{jour}.brut.tmp")
                ecrivains[jour] = open(bruts[jour], "w", encoding="utf-8")
            parcourir_archive(chemin, ecrivains, mesures, articles_vus, journal)
    finally:
        for f in ecrivains.values():
            f.close()

    # racines : on remplace les jours recalculés, on garde les autres
    chemin_racines = os.path.join(a.sortie, "racines.jsonl")
    anciennes = {}
    if os.path.exists(chemin_racines):
        with open(chemin_racines, "r", encoding="utf-8") as f:
            for ligne in f:
                if ligne.strip():
                    r = json.loads(ligne)
                    anciennes[r["jour"]] = r
    for jour in sorted(bruts):
        racine, n, archives = construire_jour(jour, bruts[jour], dossier_feuilles, journal)
        os.remove(bruts[jour])
        anciennes[jour] = {
            "jour": jour, "racine": racine, "feuilles": n, "archives": archives,
            "algo": "sha256 ; feuille = sha256('legi-ancrage/v1\\n'+LEGIARTI+'\\n'+DATE_DEBUT+'\\n'+texte) ; "
                    "feuilles triées par empreinte ; nœud = sha256(gauche||droite) ; impair promu",
        }
    with open(chemin_racines, "w", encoding="utf-8") as f:
        for jour in sorted(anciennes):
            f.write(json.dumps(anciennes[jour], ensure_ascii=False) + "\n")

    # mesures : fusion avec l'existant, par archive
    chemin_mesures = os.path.join(a.sortie, "mesures.json")
    existantes = {}
    if os.path.exists(chemin_mesures):
        with open(chemin_mesures, "r", encoding="utf-8") as f:
            existantes = json.load(f).get("archives", {})
    for base, m in mesures.items():
        m["etats"] = dict(m["etats"])
        existantes[base] = m
    total_versions = sum(m["versions"] for m in existantes.values())
    with open(chemin_mesures, "w", encoding="utf-8") as f:
        json.dump({"archives": existantes, "total_versions_toutes_archives": total_versions},
                  f, ensure_ascii=False, indent=2, sort_keys=True)
    journal(f"écrit : {chemin_racines}, {chemin_mesures}, {dossier_feuilles}/")


if __name__ == "__main__":
    main()
