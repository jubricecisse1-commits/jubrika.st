# Plateforme 18+ — socle technique (V0)

Un compte, quatre univers : **Vidéos** (érotique + éducatif séparés), **Rencontres**, **Academy**, **Communauté**.
Nom de marque à définir : « Plateforme » est un nom provisoire.

> Ce dossier est indépendant du catalogue Jubrika (`../index.html`), qui reste inchangé.
> À terme, il est recommandé de le déplacer dans un dépôt privé dédié.

## Décisions validées

| Sujet | Décision |
|---|---|
| Cœur du produit | Divertissement adulte, érotisme, rencontres. Éducation en complément. |
| Vérification d'âge | Plusieurs méthodes au choix, confidentialité d'abord. On reçoit le résultat 18+, jamais l'identité. |
| Vidéos | Catalogues érotique et éducatif séparés en base. |
| Compte | Une inscription unique pour les quatre univers. |
| Publication | Administration + créateurs vérifiés (d'abord sur invitation). Relecture obligatoire avant publication. |
| Profils | Pseudonyme seul par défaut, chaque membre choisit son niveau de visibilité. |
| Lancement | Structure juridique et pays à confirmer avec un avocat. |

## Ce qui est en place

- **Contrôle d'âge sur tout le site** (`src/proxy.ts`) : sans preuve valide, redirection vers `/verification-age`.
- **Module d'âge multi-prestataires** (`src/lib/age`) : interface commune, Yoti prévu, prestataire de test
  (désactivé en production). Preuve stockée dans un cookie HttpOnly signé (HMAC).
- **Module de paiement multi-prestataires** (`src/lib/payments`) : CCBill, Segpay, Mobile Money prévus.
  Un paiement ne donne un accès qu'après un webhook vérifié. Remboursement ou rétrofacturation = accès révoqué.
- **Contrôle d'accès centralisé** (`src/lib/access.ts`) : gratuit, Premium, abonnement créateur, achat à l'unité.
- **Schéma PostgreSQL** (`db/migrations/0001_socle.sql`), vérifié sur PostgreSQL 16 :
  - schéma `compliance` isolé pour l'identité et le consentement de chaque personne filmée ;
  - impossible de publier une vidéo non relue (contrainte en base) ;
  - idempotence des webhooks d'âge et de paiement (`UNIQUE (provider, ref)`) ;
  - signalements « mineur / non consenti / deepfake » traités en priorité, échéance 7 jours.
- **En-têtes** : `noindex`, étiquette RTA (contrôle parental), anti-iframe, HSTS.

## Lancer en local

```bash
cp .env.example .env.local   # puis changer AGE_COOKIE_SECRET
npm install
npm run dev                  # http://localhost:3000
```

Pour appliquer le schéma : `psql "$DATABASE_URL" -f db/migrations/0001_socle.sql`

## Prochaines étapes

1. Authentification (e-mail ou téléphone, mots de passe argon2id) et branchement de la base.
2. Intégration Yoti réelle (contrat + clés).
3. Paiements : brancher le premier prestataire confirmé par écrit, puis Mobile Money.
4. Hébergement vidéo compatible adulte : stockage privé, transcodage HLS, URL signées courtes.
5. Univers Rencontres (matching, messagerie), puis Communauté et Academy.

## Hébergement

Vercel et Stripe interdisent les contenus sexuellement explicites. Cette application est en Next.js standard
(`next build && next start`) et peut tourner sur n'importe quel serveur Node acceptant explicitement l'activité adulte.
