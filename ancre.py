#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ancre.py — ancre chaque racine de Merkle quotidienne sur le testnet XRPL :
celle des versions livrées (racines.jsonl) et celle de la photo du jour, tout
le droit consolidé (photos.jsonl, voir photo.py).

Usage :
    python3 -I ancre.py [--jours 2026-11-09 2026-11-10 ...] [--force]

Pour chaque ligne de racines.jsonl non encore ancrée (voir ancrages.jsonl),
envoie un Payment de 1 drop du compte testnet vers lui-même, avec un mémo :
    MemoType   = "legi/racine/<jour>"  ou  "legi/photo/<jour>"
    MemoData   = racine (32 octets, hex)
    MemoFormat = "text/plain"
Le registre XRP refuse un paiement XRP à soi-même (temREDUNDANT) : le drop
part donc vers un second compte testnet « registre », créé au même moment
(sa clé est aussi dans cles/). L'émetteur, le mémo et l'horodatage du ledger
sont ce qui compte ; la destination n'est qu'un puits de 1 drop.

La clé du compte est créée au robinet testnet à la première exécution et
rangée dans cles/testnet.json (hors git, permissions 600). Elle n'est jamais
affichée : seule l'adresse publique est imprimée.

Testnet seulement : rien de ce script ne touche le mainnet.
"""
import argparse
import datetime as dt
import json
import os
import stat
import sys

from xrpl.clients import JsonRpcClient
from xrpl.models.requests import AccountInfo, Tx
from xrpl.models.transactions import Memo, Payment
from xrpl.transaction import submit_and_wait
from xrpl.wallet import Wallet, generate_faucet_wallet

TESTNET = "https://s.altnet.rippletest.net:51234/"
ICI = os.path.dirname(os.path.abspath(__file__))
DOSSIER_CLES = os.path.join(ICI, "cles")
FICHIER_CLES = os.path.join(DOSSIER_CLES, "testnet.json")
FICHIER_RACINES = os.path.join(ICI, "racines.jsonl")
FICHIER_ANCRAGES = os.path.join(ICI, "ancrages.jsonl")
FICHIER_PHOTOS = os.path.join(ICI, "photos.jsonl")
FICHIER_ANCRAGES_PHOTOS = os.path.join(ICI, "ancrages_photos.jsonl")
# (nom dans le mémo, racines à ancrer, registre des ancrages)
SERIES = [("racine", FICHIER_RACINES, FICHIER_ANCRAGES), ("photo", FICHIER_PHOTOS, FICHIER_ANCRAGES_PHOTOS)]


def journal(s):
    print(s, file=sys.stderr, flush=True)


def charger_ou_creer_cles(client):
    """Retourne {"ancreur": Wallet, "registre": Wallet|None}. Jamais de seed affiché."""
    os.makedirs(DOSSIER_CLES, exist_ok=True)
    os.chmod(DOSSIER_CLES, stat.S_IRWXU)
    if os.path.exists(FICHIER_CLES):
        with open(FICHIER_CLES, "r", encoding="utf-8") as f:
            d = json.load(f)
        ancreur = Wallet.from_seed(d["ancreur"]["seed"])
        registre = Wallet.from_seed(d["registre"]["seed"]) if d.get("registre") else None
        journal(f"compte ancreur : {ancreur.classic_address}")
        return {"ancreur": ancreur, "registre": registre}
    journal("création du compte testnet au robinet (une seule fois)…")
    ancreur = generate_faucet_wallet(client, debug=False)
    registre = generate_faucet_wallet(client, debug=False)
    d = {
        "reseau": "xrpl-testnet",
        "cree_le": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "ancreur": {"address": ancreur.classic_address, "seed": ancreur.seed},
        "registre": {"address": registre.classic_address, "seed": registre.seed},
    }
    with open(os.open(FICHIER_CLES, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump(d, f, indent=2)
    journal(f"compte ancreur : {ancreur.classic_address}")
    journal(f"compte registre : {registre.classic_address}")
    return {"ancreur": ancreur, "registre": registre}


FICHIER_REINIT = os.path.join(ICI, "reinitialisations.jsonl")


def compte_existe(client, adresse):
    """True si le compte existe dans le dernier ledger validé, False si actNotFound."""
    r = client.request(AccountInfo(account=adresse, ledger_index="validated")).result
    if r.get("error") == "actNotFound":
        return False
    if "account_data" in r:
        return True
    raise SystemExit(f"réponse inattendue du testnet pour {adresse} : {str(r)[:160]}")


def gerer_reinitialisation(client, cles):
    """Le testnet XRPL est remis à zéro de temps en temps : comptes et transactions
    disparaissent. Si le compte ancreur n'existe plus, on archive les anciennes clés
    et les anciens ancrages (gardés comme historique, devenus invérifiables), on
    note la remise à zéro, puis on repart avec des comptes neufs du robinet."""
    ancien = cles["ancreur"].classic_address
    if compte_existe(client, ancien):
        return cles
    jour = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    journal(f"le compte ancreur {ancien} n'existe plus : remise à zéro du testnet détectée")
    archive_cles = os.path.join(DOSSIER_CLES, f"testnet-{ancien}-efface-{jour}.json")
    os.rename(FICHIER_CLES, archive_cles)
    archive_ancrages = os.path.join(ICI, f"ancrages-testnet-efface-{jour}.jsonl")
    if os.path.exists(FICHIER_ANCRAGES):
        os.rename(FICHIER_ANCRAGES, archive_ancrages)
    if os.path.exists(FICHIER_ANCRAGES_PHOTOS):
        os.rename(FICHIER_ANCRAGES_PHOTOS, os.path.join(ICI, f"ancrages_photos-testnet-efface-{jour}.jsonl"))
    nouvelles = charger_ou_creer_cles(client)
    note = {
        "constate_le": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "reseau": "xrpl-testnet",
        "ancien_ancreur": ancien,
        "nouvel_ancreur": nouvelles["ancreur"].classic_address,
        "ancrages_archives": os.path.basename(archive_ancrages),
        "note": "testnet remis à zéro : les anciennes transactions d'ancrage n'existent plus ; "
                "toutes les racines sont ré-ancrées avec le nouveau compte (date du nouvel ancrage)",
    }
    with open(FICHIER_REINIT, "a", encoding="utf-8") as f:
        f.write(json.dumps(note, ensure_ascii=False) + "\n")
    return nouvelles


def lire_jsonl(chemin):
    if not os.path.exists(chemin):
        return []
    with open(chemin, "r", encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def memo_pour(jour, racine_hex, serie="racine"):
    return Memo(
        memo_type=(f"legi/{serie}/{jour}").encode("utf-8").hex().upper(),
        memo_data=racine_hex.upper(),
        memo_format=b"text/plain".hex().upper(),
    )


def ancrer(client, cles, jour, racine_hex, serie="racine"):
    ancreur = cles["ancreur"]
    # Le registre XRP refuse un paiement XRP de soi à soi (temREDUNDANT, bloqué
    # dès le modèle par xrpl-py). Le drop part donc vers le compte « registre ».
    destinations = []
    if cles["registre"] is not None:
        destinations.append(cles["registre"].classic_address)
    else:
        destinations.append(ancreur.classic_address)
    derniere_erreur = None
    for destination in destinations:
        try:
            tx = Payment(
                account=ancreur.classic_address,
                destination=destination,
                amount="1",
                memos=[memo_pour(jour, racine_hex, serie)],
            )
            reponse = submit_and_wait(tx, client, ancreur)
        except Exception as e:  # xrpl-py refuse le paiement XRP à soi-même avant soumission
            derniere_erreur = str(e)
            journal(f"  {jour} vers {destination} refusé : {derniere_erreur[:120]}")
            continue
        r = reponse.result
        code = (r.get("meta") or {}).get("TransactionResult")
        if code != "tesSUCCESS":
            derniere_erreur = f"résultat {code}"
            journal(f"  {jour} vers {destination} : {derniere_erreur}")
            continue
        return {
            "jour": jour,
            "racine": racine_hex,
            "reseau": "xrpl-testnet",
            "tx": r.get("hash"),
            "ledger_index": r.get("ledger_index"),
            "compte": ancreur.classic_address,
            "destination": destination,
            "a_soi_meme": destination == ancreur.classic_address,
            "memo_type": f"legi/{serie}/{jour}",
            "frais_drops": r.get("tx_json", r).get("Fee"),
            "date_ledger": r.get("close_time_iso") or r.get("date"),
            "ancre_le": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        }
    raise SystemExit(f"ancrage impossible pour {jour} : {derniere_erreur}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--jours", nargs="*", help="ne traiter que ces jours (AAAA-MM-JJ)")
    p.add_argument("--force", action="store_true", help="ré-ancrer même si déjà ancré")
    a = p.parse_args()

    client = JsonRpcClient(TESTNET)
    cles = charger_ou_creer_cles(client)
    cles = gerer_reinitialisation(client, cles)
    for serie, f_racines, f_ancrages in SERIES:
        ancrer_serie(client, cles, serie, f_racines, f_ancrages, a)


def ancrer_serie(client, cles, serie, f_racines, f_ancrages, a):
    racines = {r["jour"]: r for r in lire_jsonl(f_racines)}
    deja = {x["jour"]: x for x in lire_jsonl(f_ancrages)}
    jours = sorted(a.jours) if a.jours else sorted(racines)
    for jour in jours:
        nom = jour if serie == "racine" else f"{jour} ({serie})"
        if jour not in racines:
            journal(f"{nom} : pas de racine dans {os.path.basename(f_racines)}, ignoré")
            continue
        r = racines[jour]
        if jour in deja and not a.force and deja[jour]["racine"] == r["racine"]:
            if serie == "racine":  # une seule liste « déjà ancré » dans le journal suffit
                journal(f"{nom} : déjà ancré ({deja[jour]['tx']})")
            continue
        if jour in deja and deja[jour]["racine"] != r["racine"]:
            journal(f"{nom} : la racine a changé depuis l'ancrage {deja[jour]['tx']} ; nouvel ancrage")
        journal(f"{nom} : ancrage de {r['racine']} ({r['feuilles']} feuilles)…")
        x = ancrer(client, cles, jour, r["racine"], serie)
        x["feuilles"] = r["feuilles"]
        with open(f_ancrages, "a", encoding="utf-8") as f:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
        journal(f"{nom} : tx {x['tx']} ledger {x['ledger_index']}")


if __name__ == "__main__":
    main()
