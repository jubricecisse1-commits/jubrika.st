-- =====================================================================
-- 0001_socle.sql — Socle de la plateforme (PostgreSQL 15+)
-- Un compte unique, quatre univers, paiements multi-prestataires.
--
-- Principes :
--  * Aucune pièce d'identité d'utilisateur ordinaire n'est stockée ici :
--    seulement le RÉSULTAT de la vérification d'âge.
--  * Les données de créateurs (identité, consentements) vivent dans le
--    schéma `compliance`, jamais exposé à l'API publique.
--  * Les fichiers vidéo ne sont PAS dans la base : seulement leurs clés
--    de stockage et leurs métadonnées.
--  * Les droits d'accès payants sont calculés côté serveur (entitlements),
--    jamais déduits de ce que le navigateur envoie.
-- =====================================================================

CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS citext;

CREATE SCHEMA IF NOT EXISTS compliance;

-- ---------------------------------------------------------------------
-- 1. Identité & compte
-- ---------------------------------------------------------------------
CREATE TYPE age_status AS ENUM ('unverified', 'pending', 'verified', 'rejected', 'expired');
CREATE TYPE profile_visibility AS ENUM ('pseudonym_only', 'pseudonym_photo', 'members', 'hidden');
CREATE TYPE account_status AS ENUM ('active', 'suspended', 'banned', 'deleted');

CREATE TABLE users (
  id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  email            citext UNIQUE,
  phone_e164       text UNIQUE CHECK (phone_e164 ~ '^\+[1-9][0-9]{6,14}$'),
  password_hash    text,                       -- géré par le module d'auth (argon2id)
  status           account_status NOT NULL DEFAULT 'active',
  age_status       age_status NOT NULL DEFAULT 'unverified',
  age_verified_until timestamptz,
  country_code     char(2),
  created_at       timestamptz NOT NULL DEFAULT now(),
  deleted_at       timestamptz,
  CONSTRAINT users_contact_required CHECK (email IS NOT NULL OR phone_e164 IS NOT NULL),
  CONSTRAINT users_verified_has_expiry CHECK (age_status <> 'verified' OR age_verified_until IS NOT NULL)
);

-- Profil public : pseudonyme uniquement, jamais l'identité civile.
CREATE TABLE profiles (
  user_id          uuid PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  pseudonym        citext NOT NULL UNIQUE CHECK (char_length(pseudonym) BETWEEN 3 AND 30),
  avatar_key       text,                        -- clé de stockage, facultative
  bio              text CHECK (char_length(bio) <= 500),
  city             text,
  visibility       profile_visibility NOT NULL DEFAULT 'pseudonym_only',
  updated_at       timestamptz NOT NULL DEFAULT now()
);

-- Préférences sensibles (vie sexuelle, orientation) : données de catégorie
-- particulière. Consentement explicite horodaté obligatoire.
CREATE TABLE user_preferences (
  user_id                 uuid PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  sensitive_data_consent_at timestamptz NOT NULL,
  interests               text[] NOT NULL DEFAULT '{}',
  show_in_dating          boolean NOT NULL DEFAULT false,
  blur_photos_until_match boolean NOT NULL DEFAULT true,
  updated_at              timestamptz NOT NULL DEFAULT now()
);

-- Résultat des contrôles de majorité. Pas de date de naissance, pas de document.
CREATE TYPE age_method AS ENUM ('facial_estimation', 'age_token', 'mobile_operator', 'bank', 'document');

CREATE TABLE age_verifications (
  id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id          uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  provider         text NOT NULL,               -- ex. 'yoti'
  method           age_method NOT NULL,
  provider_ref     text NOT NULL,               -- identifiant du contrôle chez le prestataire
  result           age_status NOT NULL CHECK (result IN ('pending', 'verified', 'rejected')),
  verified_at      timestamptz,
  expires_at       timestamptz,
  created_at       timestamptz NOT NULL DEFAULT now(),
  UNIQUE (provider, provider_ref)               -- idempotence des webhooks
);
CREATE INDEX age_verifications_user_idx ON age_verifications (user_id, created_at DESC);

-- ---------------------------------------------------------------------
-- 2. Créateurs & conformité (schéma isolé)
-- ---------------------------------------------------------------------
CREATE TYPE creator_status AS ENUM ('invited', 'pending_review', 'approved', 'suspended');

CREATE TABLE creators (
  user_id          uuid PRIMARY KEY REFERENCES users(id) ON DELETE RESTRICT,
  display_name     citext NOT NULL UNIQUE,
  status           creator_status NOT NULL DEFAULT 'invited',
  commission_bps   integer NOT NULL DEFAULT 2000 CHECK (commission_bps BETWEEN 0 AND 10000), -- 20 %
  approved_at      timestamptz,
  created_at       timestamptz NOT NULL DEFAULT now()
);

-- Chaque personne apparaissant dans un contenu (pas seulement le créateur).
CREATE TABLE compliance.performers (
  id                    uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  legal_name_encrypted  bytea NOT NULL,         -- chiffré applicativement
  date_of_birth_encrypted bytea NOT NULL,
  id_check_provider     text NOT NULL,
  id_check_ref          text NOT NULL,
  verified_adult_at     timestamptz NOT NULL,
  created_at            timestamptz NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------
-- 3. Univers VIDEOS (érotique et éducatif strictement séparés)
-- ---------------------------------------------------------------------
CREATE TYPE video_catalog AS ENUM ('erotic', 'educational');
CREATE TYPE video_status AS ENUM ('draft', 'in_review', 'published', 'rejected', 'removed');
CREATE TYPE access_model AS ENUM ('free', 'premium', 'creator_subscription', 'pay_per_view');

CREATE TABLE videos (
  id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  catalog          video_catalog NOT NULL,
  creator_id       uuid REFERENCES creators(user_id) ON DELETE RESTRICT, -- NULL = publié par la plateforme
  title            text NOT NULL CHECK (char_length(title) BETWEEN 3 AND 140),
  description      text,
  storage_key      text NOT NULL,               -- fichier chez l'hébergeur vidéo, jamais en base
  duration_s       integer CHECK (duration_s > 0),
  access           access_model NOT NULL DEFAULT 'premium',
  price_cents      integer CHECK (price_cents > 0),
  currency         char(3),
  status           video_status NOT NULL DEFAULT 'draft',
  reviewed_by      uuid REFERENCES users(id),
  reviewed_at      timestamptz,
  published_at     timestamptz,
  created_at       timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT videos_ppv_has_price CHECK (access <> 'pay_per_view' OR (price_cents IS NOT NULL AND currency IS NOT NULL)),
  -- Règle Visa/Mastercard : pas de publication sans relecture préalable.
  CONSTRAINT videos_published_was_reviewed CHECK (status <> 'published' OR (reviewed_by IS NOT NULL AND reviewed_at IS NOT NULL))
);
CREATE INDEX videos_catalog_published_idx ON videos (catalog, published_at DESC) WHERE status = 'published';
CREATE INDEX videos_creator_idx ON videos (creator_id);

-- Consentement documenté de CHAQUE personne visible dans une vidéo.
CREATE TABLE compliance.video_consents (
  video_id         uuid NOT NULL REFERENCES videos(id) ON DELETE RESTRICT,
  performer_id     uuid NOT NULL REFERENCES compliance.performers(id) ON DELETE RESTRICT,
  consent_doc_key  text NOT NULL,               -- document signé, stockage privé chiffré
  signed_at        timestamptz NOT NULL,
  revoked_at       timestamptz,
  PRIMARY KEY (video_id, performer_id)
);

-- ---------------------------------------------------------------------
-- 4. Monétisation (multi-prestataires : carte adulte, Mobile Money…)
-- ---------------------------------------------------------------------
CREATE TYPE plan_scope AS ENUM ('platform_premium', 'creator');
CREATE TYPE subscription_status AS ENUM ('active', 'past_due', 'canceled', 'expired');
CREATE TYPE payment_status AS ENUM ('pending', 'succeeded', 'failed', 'refunded', 'chargeback');

CREATE TABLE subscriptions (
  id                 uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id            uuid NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
  scope              plan_scope NOT NULL,
  creator_id         uuid REFERENCES creators(user_id),
  provider           text NOT NULL,
  provider_sub_ref   text NOT NULL,
  status             subscription_status NOT NULL,
  current_period_end timestamptz NOT NULL,
  created_at         timestamptz NOT NULL DEFAULT now(),
  UNIQUE (provider, provider_sub_ref),
  CONSTRAINT subs_creator_scope CHECK ((scope = 'creator') = (creator_id IS NOT NULL))
);
CREATE INDEX subscriptions_user_idx ON subscriptions (user_id) WHERE status IN ('active', 'past_due');

CREATE TABLE payments (
  id                 uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id            uuid NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
  provider           text NOT NULL,             -- ex. 'ccbill', 'segpay', 'mobile_money'
  provider_txn_ref   text NOT NULL,
  amount_cents       integer NOT NULL CHECK (amount_cents > 0),
  currency           char(3) NOT NULL,
  status             payment_status NOT NULL,
  subscription_id    uuid REFERENCES subscriptions(id),
  video_id           uuid REFERENCES videos(id),
  course_id          uuid,                      -- FK ajoutée avec le module Academy
  created_at         timestamptz NOT NULL DEFAULT now(),
  UNIQUE (provider, provider_txn_ref)           -- un webhook rejoué ne crée pas de doublon
);
CREATE INDEX payments_user_idx ON payments (user_id, created_at DESC);

-- Droits d'accès effectifs, calculés uniquement par le serveur.
CREATE TABLE entitlements (
  id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id          uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  kind             text NOT NULL CHECK (kind IN ('platform_premium', 'creator', 'video', 'course')),
  target_id        uuid,                        -- créateur, vidéo ou cours selon `kind`
  source_payment   uuid REFERENCES payments(id),
  source_subscription uuid REFERENCES subscriptions(id),
  valid_until      timestamptz,                 -- NULL = à vie (achat unitaire)
  revoked_at       timestamptz,
  created_at       timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT entitlements_target CHECK ((kind = 'platform_premium') = (target_id IS NULL))
);
CREATE INDEX entitlements_lookup_idx ON entitlements (user_id, kind, target_id) WHERE revoked_at IS NULL;

-- ---------------------------------------------------------------------
-- 5. Univers DATING
-- ---------------------------------------------------------------------
CREATE TYPE dating_intent AS ENUM ('relationship', 'casual', 'friends_with_benefits', 'open');

CREATE TABLE dating_profiles (
  user_id          uuid PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  headline         text CHECK (char_length(headline) <= 120),
  intents          dating_intent[] NOT NULL DEFAULT '{}',
  is_visible       boolean NOT NULL DEFAULT false,
  updated_at       timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE likes (
  from_user        uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  to_user          uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  created_at       timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (from_user, to_user),
  CHECK (from_user <> to_user)
);
CREATE INDEX likes_to_user_idx ON likes (to_user);

CREATE TABLE matches (
  user_a           uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  user_b           uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  created_at       timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (user_a, user_b),
  CHECK (user_a < user_b)                       -- une seule ligne par paire
);
CREATE INDEX matches_user_b_idx ON matches (user_b);

CREATE TABLE blocks (
  blocker          uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  blocked          uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  created_at       timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (blocker, blocked)
);
CREATE INDEX blocks_blocked_idx ON blocks (blocked);

CREATE TABLE conversations (
  id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_a           uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  user_b           uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  created_at       timestamptz NOT NULL DEFAULT now(),
  UNIQUE (user_a, user_b),
  CHECK (user_a < user_b)
);
CREATE INDEX conversations_user_b_idx ON conversations (user_b);

CREATE TABLE messages (
  id               bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  conversation_id  uuid NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
  sender_id        uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  body             text NOT NULL CHECK (char_length(body) BETWEEN 1 AND 4000),
  created_at       timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX messages_conversation_idx ON messages (conversation_id, id DESC);

-- ---------------------------------------------------------------------
-- 6. Univers ACADEMY
-- ---------------------------------------------------------------------
CREATE TABLE courses (
  id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  instructor_id    uuid REFERENCES creators(user_id),
  title            text NOT NULL,
  description      text,
  price_cents      integer CHECK (price_cents >= 0),
  currency         char(3),
  status           video_status NOT NULL DEFAULT 'draft',
  created_at       timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE payments ADD CONSTRAINT payments_course_fk FOREIGN KEY (course_id) REFERENCES courses(id);

CREATE TABLE lessons (
  id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  course_id        uuid NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
  position         integer NOT NULL CHECK (position > 0),
  title            text NOT NULL,
  video_id         uuid REFERENCES videos(id),
  UNIQUE (course_id, position)
);

CREATE TABLE lesson_progress (
  user_id          uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  lesson_id        uuid NOT NULL REFERENCES lessons(id) ON DELETE CASCADE,
  completed_at     timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (user_id, lesson_id)
);

-- ---------------------------------------------------------------------
-- 7. Univers COMMUNITY
-- ---------------------------------------------------------------------
CREATE TABLE communities (
  id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  slug             citext NOT NULL UNIQUE,
  name             text NOT NULL,
  is_private       boolean NOT NULL DEFAULT false,
  created_by       uuid NOT NULL REFERENCES users(id),
  created_at       timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE community_members (
  community_id     uuid NOT NULL REFERENCES communities(id) ON DELETE CASCADE,
  user_id          uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  role             text NOT NULL DEFAULT 'member' CHECK (role IN ('member', 'moderator', 'owner')),
  joined_at        timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (community_id, user_id)
);
CREATE INDEX community_members_user_idx ON community_members (user_id);

CREATE TABLE posts (
  id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  community_id     uuid NOT NULL REFERENCES communities(id) ON DELETE CASCADE,
  author_id        uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  parent_id        uuid REFERENCES posts(id) ON DELETE CASCADE, -- commentaire
  is_anonymous     boolean NOT NULL DEFAULT false,  -- masqué aux membres, connu de la modération
  body             text NOT NULL CHECK (char_length(body) BETWEEN 1 AND 10000),
  removed_at       timestamptz,
  created_at       timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX posts_community_idx ON posts (community_id, created_at DESC) WHERE removed_at IS NULL;
CREATE INDEX posts_parent_idx ON posts (parent_id);

-- ---------------------------------------------------------------------
-- 8. Signalements & modération
-- ---------------------------------------------------------------------
CREATE TYPE report_reason AS ENUM ('minor_suspected', 'non_consensual', 'stolen_content', 'deepfake',
                                   'harassment', 'fake_profile', 'fraud', 'other');
CREATE TYPE report_status AS ENUM ('open', 'in_review', 'actioned', 'dismissed');

CREATE TABLE reports (
  id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  reporter_id      uuid REFERENCES users(id) ON DELETE SET NULL, -- signalement possible sans compte
  target_type      text NOT NULL CHECK (target_type IN ('user', 'video', 'post', 'message', 'course')),
  target_id        text NOT NULL,
  reason           report_reason NOT NULL,
  details          text,
  status           report_status NOT NULL DEFAULT 'open',
  -- Mineur / non consenti / deepfake : priorité maximale, retrait conservatoire.
  priority         smallint GENERATED ALWAYS AS (
                     CASE WHEN reason IN ('minor_suspected', 'non_consensual', 'deepfake') THEN 0 ELSE 1 END
                   ) STORED,
  due_at           timestamptz NOT NULL DEFAULT now() + interval '7 days',
  created_at       timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX reports_queue_idx ON reports (priority, created_at) WHERE status IN ('open', 'in_review');

CREATE TABLE moderation_actions (
  id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  report_id        uuid REFERENCES reports(id),
  moderator_id     uuid NOT NULL REFERENCES users(id),
  action           text NOT NULL CHECK (action IN ('remove_content', 'restore_content', 'warn', 'suspend', 'ban', 'dismiss')),
  target_type      text NOT NULL,
  target_id        text NOT NULL,
  note             text,
  created_at       timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX moderation_actions_report_idx ON moderation_actions (report_id);

-- ---------------------------------------------------------------------
-- 9. Cloisonnement : l'API publique n'a jamais accès au schéma compliance.
--    (rôle `app_public` utilisé par le serveur web ; `app_compliance`
--     réservé aux outils internes de vérification.)
-- ---------------------------------------------------------------------
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'app_public') THEN CREATE ROLE app_public NOLOGIN; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'app_compliance') THEN CREATE ROLE app_compliance NOLOGIN; END IF;
END $$;

REVOKE ALL ON SCHEMA compliance FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO app_public;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO app_public;
GRANT USAGE ON SCHEMA compliance TO app_compliance;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA compliance TO app_compliance;
