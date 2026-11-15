#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verifie.py — reconstruit la preuve de Merkle d'une version d'article LEGI et la
vérifie contre la racine lue sur le testnet XRPL.

Usage :
    python3 -I verifie.py --jour 2026-11-08 --legiarti LEGIARTI000032041571 \\
        (--tar donnees/Freemium_legi_global_20261108-140000.tar.gz | --xml fichier.xml) \\
        [--conserver-xml exemples/] [--mutation] [--hors-ligne]

Étapes :
  1. retrouve la feuille (LEGIARTI, date de début) dans feuilles/<jour>.tsv ;
  2. lit le texte de l'article dans l'archive DILA (--tar, lue en flux) ou dans
     un fichier XML (--xml), le normalise comme empreintes.py et recalcule
     l'empreinte de la feuille ; avec --mutation, un caractère du texte est
     changé avant le calcul (démonstration négative) ;
  3. reconstruit le chemin de Merkle (frères à chaque niveau) depuis le fichier
     de feuilles et remonte jusqu'à la racine ;
  4. lit la transaction d'ancrage sur le testnet (ancrages.jsonl → hash → tx),
     décode le mémo legi/racine/<jour> et compare.

Code de retour : 0 si la preuve passe, 1 sinon, 2 en cas d'erreur d'usage.
"""
import argparse
import hashlib
import json
import os
import sys
import tarfile
import xml.etree.ElementTree as ET

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)  # empreintes.py est à côté (python -I retire ce dossier du chemin)
from empreintes import empreinte_feuille, lire_article, racine_merkle  # noqa: E402

TESTNET = "https://s.altnet.rippletest.net:51234/"


def journal(s):
    print(s, flush=True)


def charger_feuilles(jour):
    chemin = os.path.join(ICI, "feuilles", f"{jour}.tsv")
    if not os.path.exists(chemin):
        raise SystemExit(f"pas de fichier de feuilles pour {jour} : lancer empreintes.py d'abord")
    empreintes = []
    lignes = {}
    with open(chemin, "r", encoding="utf-8") as f:
        for ligne in f:
            if ligne.startswith("#") or not ligne.strip():
                continue
            champs = ligne.rstrip("\n").split("\t")
            empreintes.append(champs[0])
            lignes.setdefault(champs[1], []).append(champs)
    return empreintes, lignes


def chemin_merkle(empreintes_hex, index):
    """Liste de (frère_hex, position_du_frère) du bas vers le haut."""
    niveau = [bytes.fromhex(h) for h in empreintes_hex]
    chemin = []
    i = index
    while len(niveau) > 1:
        frere = i ^ 1
        if frere < len(niveau):
            chemin.append((niveau[frere].hex(), "gauche" if frere < i else "droite"))
        else:
            chemin.append((None, "promu"))
        suivant = []
        for k in range(0, len(niveau) - 1, 2):
            suivant.append(hashlib.sha256(niveau[k] + niveau[k + 1]).digest())
        if len(niveau) % 2 == 1:
            suivant.append(niveau[-1])
        niveau = suivant
        i //= 2
    return chemin, niveau[0].hex()


def remonter(feuille_hex, chemin):
    h = bytes.fromhex(feuille_hex)
    for frere, position in chemin:
        if position == "promu":
            continue
        f = bytes.fromhex(frere)
        h = hashlib.sha256(f + h).digest() if position == "gauche" else hashlib.sha256(h + f).digest()
    return h.hex()


def lire_xml_dans_tar(chemin_tar, chemin_membre):
    """Lecture en flux : s'arrête au membre voulu (peut prendre plusieurs minutes sur le freeze)."""
    with tarfile.open(chemin_tar, mode="r|gz") as tar:
        for membre in tar:
            if membre.isfile() and membre.name.split("/", 1)[-1] == chemin_membre:
                return tar.extractfile(membre).read()
    raise SystemExit(f"membre introuvable dans {chemin_tar} : {chemin_membre}")


def racine_sur_la_chaine(jour, hors_ligne):
    ancrages = {}
    chemin = os.path.join(ICI, "ancrages.jsonl")
    if os.path.exists(chemin):
        with open(chemin, "r", encoding="utf-8") as f:
            for l in f:
                if l.strip():
                    x = json.loads(l)
                    ancrages[x["jour"]] = x
    if jour not in ancrages:
        return None, None, "aucun ancrage enregistré pour ce jour"
    a = ancrages[jour]
    if hors_ligne:
        return a["racine"], a["tx"], "racine lue dans ancrages.jsonl (hors ligne, non vérifiée sur la chaîne)"
    from xrpl.clients import JsonRpcClient
    from xrpl.models.requests import Tx
    r = JsonRpcClient(TESTNET).request(Tx(transaction=a["tx"])).result
    if not r.get("validated"):
        return None, a["tx"], "transaction non validée"
    tx_json = r.get("tx_json", r)
    attendu_type = ("legi/racine/" + jour).encode("utf-8").hex().upper()
    for m in tx_json.get("Memos", []):
        memo = m.get("Memo", {})
        if memo.get("MemoType", "").upper() == attendu_type:
            return memo["MemoData"].lower(), a["tx"], f"ledger {r.get('ledger_index')} clos le {r.get('close_time_iso')}"
    return None, a["tx"], "mémo legi/racine absent de la transaction"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--jour", required=True)
    p.add_argument("--legiarti", required=True)
    p.add_argument("--debut", help="date de début de vigueur si plusieurs feuilles portent ce LEGIARTI")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--tar", help="archive DILA où lire l'article")
    g.add_argument("--xml", help="fichier XML de l'article déjà extrait")
    p.add_argument("--conserver-xml", metavar="DOSSIER", help="copier l'XML lu dans l'archive vers ce dossier")
    p.add_argument("--mutation", action="store_true", help="changer un caractère du texte avant le calcul")
    p.add_argument("--hors-ligne", action="store_true", help="ne pas interroger le testnet")
    a = p.parse_args()

    empreintes, lignes = charger_feuilles(a.jour)
    candidats = lignes.get(a.legiarti, [])
    if a.debut:
        candidats = [c for c in candidats if c[2] == a.debut]
    if not candidats:
        journal(f"ÉCHEC : {a.legiarti} absent des feuilles du {a.jour}")
        return 1
    if len(candidats) > 1:
        journal("plusieurs feuilles, préciser --debut : " + ", ".join(c[2] for c in candidats))
        return 2
    feuille = candidats[0]
    empreinte_attendue, legiarti, debut, fin, etat, archive, chemin_membre, titre = feuille[:8]

    if a.xml:
        with open(a.xml, "rb") as f:
            xml = f.read()
    else:
        journal(f"lecture de {chemin_membre} dans {os.path.basename(a.tar)} (flux)…")
        xml = lire_xml_dans_tar(a.tar, chemin_membre)
        if a.conserver_xml:
            os.makedirs(a.conserver_xml, exist_ok=True)
            cible = os.path.join(a.conserver_xml, f"{legiarti}.xml")
            with open(cible, "wb") as f:
                f.write(xml)
            journal(f"XML conservé : {cible}")
    art = lire_article(xml)
    if art is None or art["id"] != legiarti:
        journal("ÉCHEC : le XML lu n'est pas cet article")
        return 1
    texte = art["texte"]
    if a.mutation:
        if not texte:
            journal("texte vide, mutation impossible")
            return 2
        milieu = len(texte) // 2
        c = texte[milieu]
        remplacant = "x" if c != "x" else "y"
        texte = texte[:milieu] + remplacant + texte[milieu + 1:]
        journal(f"MUTATION : caractère {milieu} « {c} » remplacé par « {remplacant} »")

    journal(f"article    : {titre} — art. {art['num']} ({legiarti})")
    journal(f"vigueur    : du {debut} au {fin} ({etat})")
    journal(f"texte      : {len(texte)} caractères : « {texte[:110]}{'…' if len(texte) > 110 else ''} »")
    calculee = empreinte_feuille(legiarti, art["debut"], texte)
    journal(f"feuille attendue : {empreinte_attendue}")
    journal(f"feuille calculée : {calculee}")

    index = empreintes.index(empreinte_attendue)
    chemin, racine_locale = chemin_merkle(empreintes, index)
    racine_reconstruite = remonter(calculee, chemin)
    journal(f"preuve     : feuille {index + 1}/{len(empreintes)}, {len(chemin)} niveaux")
    journal(f"racine reconstruite : {racine_reconstruite}")

    racine_chaine, tx, detail = racine_sur_la_chaine(a.jour, a.hors_ligne)
    journal(f"racine sur chaîne   : {racine_chaine} ({detail}; tx {tx})")

    if racine_chaine is None:
        journal("ÉCHEC : pas de racine ancrée lisible")
        return 1
    if racine_reconstruite == racine_chaine and calculee == empreinte_attendue:
        journal(f"PREUVE OK : ce texte de {legiarti} est bien dans la racine ancrée du {a.jour}")
        return 0
    journal(f"PREUVE ÉCHOUÉE : le texte ne correspond pas à la racine ancrée du {a.jour}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
