#!/usr/bin/env python3
"""Générateur statique du site steami.cc (Python 3 uniquement, sans dépendances).

Lit data/contenu.json et produit le site prêt à déployer dans dist/ :
  - dist/index.html
  - dist/confidentialite/index.html
  - dist/assets/...
  - dist/CNAME (si présent à la racine)
  - dist/.nojekyll
"""

from __future__ import annotations

import html
import json
import shutil
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
FICHIER_CONTENU = RACINE / "data" / "contenu.json"
DOSSIER_DIST = RACINE / "dist"

ICONES_HERO: dict[str, str] = {
    "capteurs": (
        '<svg viewBox="0 0 28 28" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<circle cx="14" cy="14" r="2.5" fill="currentColor"/>'
        '<path d="M9.8 9.8a6 6 0 0 0 0 8.4m8.4 0a6 6 0 0 0 0-8.4"/>'
        '<path d="M6.8 6.8a10.2 10.2 0 0 0 0 14.4m14.4 0a10.2 10.2 0 0 0 0-14.4"/>'
        "</svg>"
    ),
    "ouvert": (
        '<svg viewBox="0 0 28 28" fill="none" aria-hidden="true">'
        '<path d="M14 3a11 11 0 1 0 3.7 21.35l-2.3-6.25a4.5 4.5 0 1 1-2.8 0l-2.3 6.25A11 11 0 0 0 14 3Z" '
        'fill="currentColor"/>'
        "</svg>"
    ),
    "multi": (
        '<svg viewBox="0 0 28 28" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<rect x="4" y="4" width="20" height="20" rx="3"/>'
        '<path d="M10 11l-3 3 3 3"/>'
        '<path d="M18 11l3 3-3 3"/>'
        '<line x1="15" y1="9" x2="13" y2="19"/>'
        "</svg>"
    ),
}


def e(texte: str) -> str:
    """Échappe le texte pour une insertion sûre en HTML."""
    return html.escape(str(texte), quote=True)


def attributs_lien(url: str) -> str:
    """Ajoute target=_blank et rel=noopener noreferrer aux liens externes."""
    if url.startswith(("http://", "https://")):
        return f'href="{e(url)}" target="_blank" rel="noopener noreferrer"'
    return f'href="{e(url)}"'


def valider_contenu(data: dict, racine: Path = RACINE) -> list[str]:
    """Vérifie la structure de contenu.json et l'existence des images référencées."""
    erreurs: list[str] = []
    sections_requises = [
        "site",
        "navigation",
        "hero",
        "la_carte",
        "fonctionnalites",
        "programmation",
        "specifications",
        "projets",
        "tester",
        "pied_de_page",
        "confidentialite",
    ]
    for cle in sections_requises:
        if cle not in data:
            erreurs.append(f"Section manquante dans data/contenu.json : {cle}")
    if erreurs:
        return erreurs

    images_a_verifier = [
        data["site"]["logo"],
        data["site"]["favicon"],
        data["site"]["favicon_svg"],
        data["site"]["image_partage"],
        data["hero"]["image"],
        data["la_carte"]["illustration"],
        *[c["image"] for c in data["fonctionnalites"]["cartes"]],
        *[env["logo"] for env in data["programmation"]["environnements"]],
        *[p["logo"] for p in data["projets"]["liste"]],
        data["tester"]["illustration"],
        *[f["logo"] for f in data["pied_de_page"]["financeurs"]],
    ]
    for rel in images_a_verifier:
        if not (racine / rel).is_file():
            erreurs.append(f"Image introuvable : {rel}")

    for pt in data["hero"]["points_cles"]:
        if pt["icone"] not in ICONES_HERO:
            erreurs.append(f"Icône inconnue dans hero.points_cles : {pt['icone']}")

    return erreurs


def rendre_entete(data: dict, prefixe: str) -> str:
    site = data["site"]
    nav = data["navigation"]
    accueil = f"{prefixe}index.html" if prefixe else "#haut"

    liens_html = []
    liens_mobile = []
    for item in nav["liens"]:
        cible = item["lien"]
        if cible.startswith("#") and prefixe:
            cible = f"{prefixe}{cible}"
        liens_html.append(f'          <li><a {attributs_lien(cible)}>{e(item["libelle"])}</a></li>')
        liens_mobile.append(f'          <a {attributs_lien(cible)}>{e(item["libelle"])}</a>')

    action = nav["action"]
    liens_mobile.append(
        f'          <a class="bouton-steami" {attributs_lien(action["lien"])}>'
        f'{e(action["libelle"])}</a>'
    )

    return f"""  <header class="entete">
    <div class="conteneur entete-interieur">
      <a class="marque" href="{e(accueil)}" aria-label="Accueil {e(site['nom'])}">
        <img src="{e(prefixe + site['logo'])}" alt="Logo {e(site['nom'])}" width="54" height="54">
      </a>
      <nav class="nav-bureau" aria-label="Navigation principale">
        <ul class="nav-liens">
{chr(10).join(liens_html)}
        </ul>
        <a class="bouton-steami" {attributs_lien(action['lien'])}>{e(action['libelle'])}</a>
      </nav>
      <details class="menu-mobile">
        <summary aria-label="Ouvrir le menu">Menu</summary>
        <div class="menu-mobile-panneau">
{chr(10).join(liens_mobile)}
        </div>
      </details>
    </div>
  </header>"""


def rendre_pied_de_page(data: dict, prefixe: str) -> str:
    site = data["site"]
    pied = data["pied_de_page"]
    lien_conf = f"{prefixe}confidentialite/"

    liens_doc = "\n".join(
        f'          <li><a {attributs_lien(item["lien"])}>{e(item["libelle"])}</a></li>'
        for item in pied["liens"]
    )
    def rendre_financeur(f: dict) -> str:
        img = f'<img src="{e(prefixe + f["logo"])}" alt="{e(f["alt"])}" loading="lazy">'
        if f.get("lien"):
            return f"        <a {attributs_lien(f['lien'])}>{img}</a>"
        return f"        {img}"

    financeurs = "\n".join(rendre_financeur(f) for f in pied["financeurs"])

    return f"""  <footer class="pied-de-page" id="contact">
    <div class="conteneur pied-corps">
      <div class="pied-marque">
        <img src="{e(prefixe + site['logo'])}" alt="Logo {e(site['nom'])}" width="52" height="52" loading="lazy">
        <div>
          <div class="pied-marque-nom">{e(site['nom'])}</div>
          <div class="pied-marque-slogan">{e(site['slogan'])}</div>
        </div>
      </div>
      <div class="pied-grille">
        <div class="pied-colonne">
          <h3>{e(pied['contact_titre'])}</h3>
          <p>{e(pied['contact_intro'])}<br><a href="mailto:{e(pied['email'])}">{e(pied['email'])}</a></p>
          <p class="pied-financement">{e(pied['financement'])}</p>
        </div>
        <div class="pied-colonne">
          <h3>{e(pied['documentation_titre'])}</h3>
          <ul class="pied-liste">
{liens_doc}
          </ul>
        </div>
      </div>
      <div class="financeurs-bandeau" aria-label="Partenaires et financeurs">
{financeurs}
      </div>
    </div>
    <div class="pied-copyright">
      <span>{e(pied['copyright'])} -</span>
      <a href="{e(lien_conf)}">{e(data['confidentialite']['titre'])}</a>
    </div>
  </footer>
  <a class="retour-haut" href="#haut" aria-label="Revenir en haut de la page">
    <span class="retour-haut-carre" aria-hidden="true">&#9650;</span>
  </a>"""


def rendre_layout(
    data: dict,
    *,
    titre: str,
    description: str,
    url_canonique: str,
    contenu_main: str,
    prefixe: str = "",
) -> str:
    site = data["site"]
    og_image = f"{site['url'].rstrip('/')}/{site['image_partage']}"
    verif = (
        f'\n  <meta name="google-site-verification" content="{e(site["google_site_verification"])}">'
        if site.get("google_site_verification")
        else ""
    )

    return f"""<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(titre)}</title>
  <meta name="description" content="{e(description)}">
  <link rel="canonical" href="{e(url_canonique)}">
  <link rel="icon" href="{e(prefixe + site['favicon'])}" sizes="32x32">
  <link rel="icon" href="{e(prefixe + site['favicon_svg'])}" type="image/svg+xml">
  <meta property="og:type" content="website">
  <meta property="og:locale" content="fr_FR">
  <meta property="og:site_name" content="{e(site['nom'])}">
  <meta property="og:title" content="{e(titre)}">
  <meta property="og:description" content="{e(description)}">
  <meta property="og:url" content="{e(url_canonique)}">
  <meta property="og:image" content="{e(og_image)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{e(titre)}">
  <meta name="twitter:description" content="{e(description)}">
  <meta name="twitter:image" content="{e(og_image)}">{verif}
  <script>document.documentElement.classList.add('js-prete');</script>
  <link rel="stylesheet" href="{e(prefixe)}assets/css/style.css">
</head>
<body id="haut">
  <a class="lien-evitement" href="#contenu">Aller au contenu principal</a>
{rendre_entete(data, prefixe)}
  <main id="contenu">
{contenu_main}
  </main>
{rendre_pied_de_page(data, prefixe)}
  <script src="{e(prefixe)}assets/js/main.js" defer></script>
</body>
</html>
"""


def rendre_accueil(data: dict) -> str:
    hero = data["hero"]
    la_carte = data["la_carte"]
    fonc = data["fonctionnalites"]
    prog = data["programmation"]
    specs = data["specifications"]
    projets = data["projets"]
    tester = data["tester"]

    slogan_lignes = "\n".join(f"            <span>{e(ligne)}</span>" for ligne in hero["slogan_lignes"])
    points_cles = "\n".join(
        f"""            <li class="hero-point">
              <span class="hero-point-icone">{ICONES_HERO[pt['icone']]}</span>
              <span>{e(pt['texte'])}</span>
            </li>"""
        for pt in hero["points_cles"]
    )
    paragraphes_carte = "\n".join(f"          <p>{e(p)}</p>" for p in la_carte["paragraphes"])
    cartes_fonc = "\n".join(
        f"""        <article class="carte-fonctionnalite" data-anim="float" style="--delai: {(i % 4) * 140}ms">
          <div class="vignette-encadree">
            <img src="{e(c['image'])}" alt="{e(c['image_alt'])}" loading="lazy">
          </div>
          <h3>{e(c['titre'])}</h3>
          <p class="sous-titre">{e(c['sous_titre'])}</p>
          <p>{e(c['texte'])}</p>
        </article>"""
        for i, c in enumerate(fonc["cartes"])
    )
    cartes_prog = "\n".join(
        f"""        <article class="colonne-environnement" data-anim="float" style="--delai: {i * 160}ms">
          <h3>{e(env['titre'])}</h3>
          <div class="colonne-environnement-logo">
            <img src="{e(env['logo'])}" alt="{e(env['bouton'])}" loading="lazy">
          </div>
          <p>{e(env['description'])}</p>
          <a class="bouton-steami" {attributs_lien(env['lien'])}>{e(env['bouton'])}</a>
        </article>"""
        for i, env in enumerate(prog["environnements"])
    )
    lignes_specs = "\n".join(
        f"""            <tr>
              <th scope="row">{e(ligne['cle'])}</th>
              <td>{e(ligne['valeur'])}</td>
            </tr>"""
        for ligne in specs["lignes"]
    )
    cartes_projets = "\n".join(
        f"""        <article class="carte-projet" data-anim="float" style="--delai: {i * 120}ms">
          <div class="projet-vignette">
            <img src="{e(pr['logo'])}" alt="{e(pr['nom'])}" loading="lazy">
          </div>
          <h3>{e(pr['nom'])}</h3>
          <p>{e(pr['description'])}</p>
          <a class="bouton-steami bouton-plein" {attributs_lien(pr['lien'])}>En savoir plus</a>
        </article>"""
        for i, pr in enumerate(projets["liste"])
    )

    main = f"""    <section class="hero">
      <div class="conteneur hero-grille">
        <div class="hero-texte" data-anim="fade">
          <h1>{e(hero['titre'])}</h1>
          <p class="hero-slogan">
{slogan_lignes}
          </p>
          <p class="hero-soustitre">{e(hero['sous_titre'])}</p>
          <ul class="hero-points">
{points_cles}
          </ul>
        </div>
        <div class="hero-visuel" data-anim="float" style="--delai: 120ms">
          <img src="{e(hero['image'])}" alt="{e(hero['image_alt'])}">
        </div>
      </div>
    </section>

    <section class="section-bonjour" id="la-carte">
      <div class="conteneur bonjour-grille">
        <div class="bonjour-visuel" data-anim="float">
          <img src="{e(la_carte['illustration'])}" alt="{e(la_carte['illustration_alt'])}" loading="lazy">
        </div>
        <div class="bonjour-texte" data-anim="fade" style="--delai: 100ms">
          <h2>{e(la_carte['titre'])}</h2>
{paragraphes_carte}
          <p class="bonjour-accroche">{e(la_carte['accroche'])}</p>
        </div>
      </div>
    </section>

    <section class="section-fonctionnalites" id="fonctionnalites">
      <div class="conteneur">
        <h2 data-anim="fade">{e(fonc['titre'])}</h2>
        <div class="grille-fonctionnalites">
{cartes_fonc}
        </div>
      </div>
    </section>

    <section class="section-programmation" id="programmation">
      <div class="conteneur">
        <h2 data-anim="fade">{e(prog['titre'])}</h2>
        <hr class="programmation-separateur">
        <div class="grille-programmation">
{cartes_prog}
        </div>
      </div>
    </section>

    <section class="section-specifications" id="specifications">
      <div class="conteneur">
        <div class="specs-entete" data-anim="fade">
          <h2>{e(specs['titre'])}</h2>
          <a class="bouton-steami bouton-blanc" {attributs_lien(specs['bouton_wiki']['lien'])}>{e(specs['bouton_wiki']['libelle'])}</a>
        </div>
        <div class="specs-cadre" data-anim="float" style="--delai: 80ms">
          <table class="specs-tableau">
            <tbody>
{lignes_specs}
            </tbody>
          </table>
        </div>
      </div>
    </section>

    <section class="section-projets" id="projets">
      <div class="conteneur">
        <div class="projets-entete" data-anim="fade">
          <h2>{e(projets['titre'])}</h2>
          <p>{e(projets['sous_titre'])}</p>
        </div>
        <div class="grille-projets">
{cartes_projets}
        </div>
      </div>
    </section>

    <section class="section-tester" id="tester">
      <div class="conteneur tester-grille">
        <div class="tester-texte" data-anim="fade">
          <h2>{e(tester['titre'])}</h2>
          <p>{e(tester['texte'])}</p>
          <p class="tester-contact">{e(tester['libelle_contact'])} &rarr; <a href="mailto:{e(tester['email'])}">{e(tester['email'])}</a></p>
        </div>
        <div class="tester-visuel" data-anim="float" style="--delai: 120ms">
          <img src="{e(tester['illustration'])}" alt="{e(tester['illustration_alt'])}" loading="lazy">
        </div>
      </div>
    </section>"""

    return rendre_layout(
        data,
        titre=data["site"]["titre"],
        description=data["site"]["description"],
        url_canonique=f"{data['site']['url'].rstrip('/')}/",
        contenu_main=main,
        prefixe="",
    )


def rendre_confidentialite(data: dict) -> str:
    conf = data["confidentialite"]
    blocs = []
    for sec in conf["sections"]:
        paragraphes = "\n".join(f"        <p>{e(p)}</p>" for p in sec["paragraphes"])
        blocs.append(f"        <h2>{e(sec['titre'])}</h2>\n{paragraphes}")

    main = f"""    <section class="page-texte">
      <div class="conteneur page-texte-interieur">
        <a class="retour-accueil" href="../">&larr; Retour à l'accueil</a>
        <h1>{e(conf['titre'])}</h1>
{chr(10).join(blocs)}
      </div>
    </section>"""

    return rendre_layout(
        data,
        titre=f"{conf['titre']} — {data['site']['nom']}",
        description=conf["description"],
        url_canonique=f"{data['site']['url'].rstrip('/')}/confidentialite/",
        contenu_main=main,
        prefixe="../",
    )


def build(racine: Path = RACINE, dossier_dist: Path = DOSSIER_DIST) -> None:
    contenu_path = racine / "data" / "contenu.json"
    data = json.loads(contenu_path.read_text(encoding="utf-8"))

    erreurs = valider_contenu(data, racine)
    if erreurs:
        for err in erreurs:
            print(f"ERREUR : {err}", file=sys.stderr)
        raise SystemExit(1)

    if dossier_dist.exists():
        shutil.rmtree(dossier_dist)
    dossier_dist.mkdir(parents=True)

    (dossier_dist / "index.html").write_text(rendre_accueil(data), encoding="utf-8")

    dossier_conf = dossier_dist / "confidentialite"
    dossier_conf.mkdir()
    (dossier_conf / "index.html").write_text(rendre_confidentialite(data), encoding="utf-8")

    shutil.copytree(racine / "assets", dossier_dist / "assets")

    cname = racine / "CNAME"
    if cname.is_file():
        shutil.copy2(cname, dossier_dist / "CNAME")

    (dossier_dist / ".nojekyll").write_text("", encoding="utf-8")


if __name__ == "__main__":
    build()
    print(f"Site généré dans {DOSSIER_DIST}")
