# Site Haïko – dossier Netlify

Contenu : pages HTML statiques, /images (WebP), site.css, site.js, embeds.js (avis Google, Instagram, carte – chargés après accord cookies), sitemap.xml, robots.txt, llms.txt, _redirects, _headers, 404.html.

## Mise en ligne
1. Netlify → Add new site → Deploy manually → glisser ce dossier. Vérifier tout sur l'adresse *.netlify.app (Site settings → Visitor access → Password protection si possible, pour qu'elle ne soit pas indexée).
2. Domain management → ajouter www.centrehaiko.com (domaine principal) et centrehaiko.com.
3. DNS chez votre registrar : pointer www (CNAME) et la racine (A / ALIAS) vers Netlify, en GARDANT les enregistrements MX et TXT de Google Workspace (sinon contact@centrehaiko.com est coupé).
4. HTTPS : activer le certificat Let's Encrypt ; la version sans www redirige vers www automatiquement.
5. Forms → activer la détection ; Form notifications → e-mail vers contact@centrehaiko.com (formulaires « diagnostic-noel-infinity-core » et « newsletter »).
6. Elfsight → ajouter centrehaiko.com aux domaines autorisés des 2 widgets.
7. Search Console → supprimer les 3 anciens sitemaps Wix, envoyer sitemap.xml, demander l'indexation des pages principales.
8. Garder le site Wix (sans domaine) 2 à 4 semaines avant de le supprimer.

Google Analytics 4 : G-LNGH1HYNEW, avec mode consentement (aucune mesure avant « Accepter »). Événements suivis : clic_reservation (Planity), clic_telephone.
