#!/usr/bin/env python3
"""Tests unitaires du générateur statique steami.cc."""

from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from scripts import build


class TestBuildSite(unittest.TestCase):
    def setUp(self) -> None:
        self.data = json.loads(build.FICHIER_CONTENU.read_text(encoding="utf-8"))

    def test_contenu_valide(self) -> None:
        self.assertEqual(build.valider_contenu(self.data), [])

    def test_detecte_image_manquante(self) -> None:
        copie = copy.deepcopy(self.data)
        copie["hero"]["image"] = "assets/img/inexistante.png"
        erreurs = build.valider_contenu(copie)
        self.assertTrue(any("inexistante.png" in err for err in erreurs))

    def test_favicon_svg_et_repli_ico(self) -> None:
        html_out = build.rendre_accueil(self.data)
        self.assertIn('href="assets/img/favicon.ico" sizes="32x32"', html_out)
        self.assertIn('href="assets/img/favicon.svg" type="image/svg+xml"', html_out)

    def test_detecte_icone_inconnue(self) -> None:
        copie = copy.deepcopy(self.data)
        copie["hero"]["points_cles"][0]["icone"] = "inconnue"
        erreurs = build.valider_contenu(copie)
        self.assertTrue(any("inconnue" in err for err in erreurs))

    def test_echappement_html(self) -> None:
        copie = copy.deepcopy(self.data)
        copie["hero"]["titre"] = '<script>alert("xss")</script>'
        html_out = build.rendre_accueil(copie)
        self.assertNotIn("<script>alert", html_out)
        self.assertIn("&lt;script&gt;", html_out)

    def test_generation_complete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp) / "dist"
            build.build(build.RACINE, dist)
            index = (dist / "index.html").read_text(encoding="utf-8")
            conf = (dist / "confidentialite" / "index.html").read_text(encoding="utf-8")

            self.assertIn("STeaMi !", index)
            self.assertIn("5 capteurs (7 grandeurs)", index)
            self.assertIn("~91,7 × 61,1 mm", index)
            self.assertIn("contact@labaixbidouille.com", index)
            self.assertNotIn("contact@labaixbidouille.fr", index)
            self.assertIn("https://www.gouvernement.fr/france-2030", index)
            self.assertIn("https://wiki.steami.cc/", index)
            self.assertIn("https://wiki.labaixbidouille.com/projets/inovmicro-exao", index)
            self.assertNotIn("wixstatic.com", index)
            self.assertIn("Politique de confidentialité", conf)
            if (build.RACINE / "CNAME").is_file():
                self.assertEqual((dist / "CNAME").read_text(encoding="utf-8").strip(), "steami.cc")
            self.assertTrue((dist / ".nojekyll").is_file())
            self.assertTrue((dist / "assets" / "css" / "style.css").is_file())
            self.assertTrue((dist / "assets" / "fonts" / "space-grotesk-latin.woff2").is_file())
            self.assertTrue((dist / "assets" / "fonts" / "figtree-latin.woff2").is_file())
            self.assertTrue((dist / "assets" / "js" / "main.js").is_file())
            self.assertIn('assets/js/main.js', index)
            self.assertIn('data-anim="float"', index)


if __name__ == "__main__":
    unittest.main()
