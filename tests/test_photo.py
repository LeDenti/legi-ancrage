"""Tests de photo.py sur de petites archives fabriquées : python3 tests/test_photo.py"""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import tarfile
import tempfile
import types
import unittest

RACINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
_s = importlib.util.spec_from_file_location("photo", os.path.join(RACINE, "photo.py"))
photo = importlib.util.module_from_spec(_s)
_s.loader.exec_module(photo)
photo.journal = lambda s: None

T1 = "global/code_et_TNC_en_vigueur/code_en_vigueur/LEGI/TEXT/00/00/06/07/00/LEGITEXT000006070001"
T1N = T1.replace("en_vigueur", "non_vigueur")
T10 = T1 + "0"  # voisin dont le nom commence comme T1 : ne doit pas partir avec lui


def ident(n):
    return f"LEGIARTI{n:012d}"


def chemin(texte, n):
    return f"{texte}/article/LEGI/ARTI/00/00/00/00/{n:02d}/{ident(n)}"


def xml(n, debut, fin, etat, texte="Texte."):
    return (f"<ARTICLE><META><META_COMMUN><ID>{ident(n)}</ID></META_COMMUN><META_SPEC><META_ARTICLE>"
            f"<NUM>{n}</NUM><ETAT>{etat}</ETAT><DATE_DEBUT>{debut}</DATE_DEBUT><DATE_FIN>{fin}</DATE_FIN>"
            f"</META_ARTICLE></META_SPEC></META><BLOC_TEXTUEL><CONTENU>{texte}</CONTENU></BLOC_TEXTUEL></ARTICLE>")


class Photo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name
        self.base = os.path.join(self.d, "e.sqlite")
        self.photos = os.path.join(self.d, "photos.jsonl")

    def tearDown(self):
        self.tmp.cleanup()

    def archive(self, horodate, articles, supprimes=(), dossiers=(), complete=False):
        nom = ("Freemium_legi_global_" if complete else "LEGI_") + horodate + ".tar.gz"
        tete = "" if complete else f"{horodate}/legi/"
        p = os.path.join(self.d, nom)
        with tarfile.open(p, "w:gz") as t:
            def ajoute(n, s):
                i = tarfile.TarInfo(n); b = s.encode(); i.size = len(b); t.addfile(i, io.BytesIO(b))
            if not complete:
                ajoute(f"{horodate}/liste_suppression_legi.dat", "\n".join("legi/" + c for c in supprimes) + "\n")
                ajoute(f"{horodate}/liste_suppression_legi_dossier.dat", "\n".join(f"legi/{c} D" for c in dossiers) + "\n")
            for c, x in articles:
                ajoute(tete + c + ".xml", x)
        return p

    def applique(self, *archives, **k):
        photo.cmd_appliquer(types.SimpleNamespace(base=self.base, photos=self.photos, archives=list(archives), jusqua=k.get("jusqua")))
        return photo.lire_photos(self.photos)

    def etat(self):
        return {r[0]: r[1:4] for r in photo.lignes_photo(photo.ouvrir(self.base))}

    def image(self):
        return self.archive("20261108-140000", [
            (chemin(T1, 1), xml(1, "2016-10-01", "2999-01-01", "VIGUEUR")),
            (chemin(T1, 2), xml(2, "2010-01-01", "2999-01-01", "VIGUEUR")),
            (chemin(T10, 3), xml(3, "2010-01-01", "2999-01-01", "VIGUEUR")),
        ], complete=True)

    def test_mise_a_jour_change_la_periode(self):
        maj = self.archive("20261109-210000", [(chemin(T1, 1), xml(1, "2016-10-01", "2026-12-01", "MODIFIE"))])
        p = self.applique(self.image(), maj)
        self.assertEqual(self.etat()[ident(1)], ("2016-10-01", "2026-12-01", "MODIFIE"))
        self.assertNotEqual(p["2026-11-08"]["racine"], p["2026-11-09"]["racine"])

    def test_supprime_et_livre_le_meme_jour_reste(self):
        maj = self.archive("20261109-210000", [(chemin(T1, 2), xml(2, "2010-01-01", "2999-01-01", "VIGUEUR"))],
                           supprimes=[chemin(T1, 2), chemin(T1, 1)])
        self.applique(self.image(), maj)
        self.assertIn(ident(2), self.etat())
        self.assertNotIn(ident(1), self.etat())

    def test_dossier_supprime_et_deplace(self):
        maj = self.archive("20261109-210000", [(chemin(T1N, 1), xml(1, "2016-10-01", "2026-11-09", "ABROGE"))], dossiers=[T1])
        self.applique(self.image(), maj)
        self.assertEqual(self.etat(), {ident(1): ("2016-10-01", "2026-11-09", "ABROGE"),
                                       ident(3): ("2010-01-01", "2999-01-01", "VIGUEUR")})

    def test_copies_contradictoires_ne_tranchent_pas(self):
        maj = self.archive("20261109-210000", [(chemin(T1N, 1), xml(1, "2016-10-01", "2020-01-01", "ABROGE"))])
        p = self.applique(self.image(), maj)
        self.assertEqual(self.etat()[ident(1)], ("", "", "CONTRADICTOIRE"))
        self.assertEqual((p["2026-11-09"]["contradictoires"], p["2026-11-09"]["feuilles"]), (1, 3))

    def test_copies_qui_ne_different_que_par_l_etat(self):
        maj = self.archive("20261109-210000", [
            (chemin(T1, 1), xml(1, "2016-10-01", "2026-12-01", "ABROGE_DIFF")),
            (chemin(T1N, 1), xml(1, "2016-10-01", "2026-12-01", "ABROGE")),
            (chemin(T1N, 2), xml(2, "2010-01-01", "2999-01-01", ""))])
        p = self.applique(self.image(), maj)
        self.assertEqual(self.etat()[ident(1)], ("2016-10-01", "2026-12-01", "ABROGE+ABROGE_DIFF"))
        self.assertEqual(self.etat()[ident(2)], ("2010-01-01", "2999-01-01", "VIGUEUR"))
        self.assertEqual(p["2026-11-09"]["contradictoires"], 0)

    def test_rejouer_ne_change_rien_et_ordre_impose(self):
        img = self.image()
        maj = self.archive("20261110-210000", [(chemin(T1, 4), xml(4, "2026-11-10", "2999-01-01", "VIGUEUR"))])
        p1 = self.applique(img, maj)
        self.assertEqual(self.applique(maj, img), p1)
        with self.assertRaises(SystemExit):
            self.applique(self.archive("20261109-210000", []))

    def test_deux_livraisons_le_meme_jour_une_photo(self):
        a = self.archive("20261109-100000", [(chemin(T1, 1), xml(1, "2016-10-01", "2026-12-01", "MODIFIE"))])
        b = self.archive("20261109-210000", [(chemin(T1, 1), xml(1, "2016-10-01", "2027-01-01", "MODIFIE"))])
        p = self.applique(self.image(), a, b)
        self.assertEqual(sorted(p), ["2026-11-08", "2026-11-09"])
        self.assertEqual(self.etat()[ident(1)][1], "2027-01-01")

    def test_preuve_se_refait_a_la_main(self):
        self.applique(self.image())
        for n in (1, 2, 3):
            s = io.StringIO()
            with contextlib.redirect_stdout(s):
                photo.cmd_preuve(types.SimpleNamespace(base=self.base, photos=self.photos, legiarti=ident(n)))
            q = json.loads(s.getvalue())
            h = hashlib.sha256("\n".join(["legi-ancrage/v2", q["legiarti"], q["debut"], q["fin"], q["etat"], q["feuille_v1"]]).encode()).digest()
            i, taille, k = q["rang"], q["feuilles"], 0
            while taille > 1:
                if i % 2 == 1 or i + 1 < taille:
                    v = bytes.fromhex(q["preuve"][k]); k += 1
                    h = hashlib.sha256(v + h if i % 2 else h + v).digest()
                i, taille = i // 2, (taille + 1) // 2
            self.assertEqual((h.hex(), k), (q["racine"], len(q["preuve"])))


if __name__ == "__main__":
    unittest.main()
