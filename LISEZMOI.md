# centrehaiko.com

Site du Centre Haïko, publié automatiquement par Netlify à chaque envoi sur la branche `main`.

- `site/` : le site tel qu'il est en ligne (pages HTML, images, `_redirects`, `sitemap.xml`…).
- `_outils-blog/` : l'outil qui crée les articles du blog (un article chaque mardi, publié automatiquement).
  - `articles/` : une source par article publié par l'outil.
  - `generer_blog.py` : crée la page de l'article, l'ajoute au blog (`blog.html`) et au `sitemap.xml`.

## Mettre à jour le design du site

1. Exporter le nouveau site depuis Claude Design.
2. Sur GitHub, remplacer le contenu du dossier `site` par le nouvel export (glisser-déposer).
3. Netlify publie tout seul. Le mardi suivant, les articles créés par l'outil sont remis en place
   automatiquement s'ils manquaient dans l'export.

⚠️ Ne plus glisser le site directement dans Netlify : passer par GitHub, sinon le blog n'est plus mis à jour.
