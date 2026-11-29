// Module de vérification d'âge — indépendant du reste de la plateforme.
// La plateforme ne reçoit JAMAIS de date de naissance ni de document :
// uniquement « majeur / non majeur », la méthode et l'identifiant du contrôle.

import { sign, verify } from "@/lib/signed-token";

export type AgeMethod = "facial_estimation" | "age_token" | "mobile_operator" | "bank" | "document";

export interface AgeCheckResult {
  provider: string;
  method: AgeMethod;
  providerRef: string; // identifiant du contrôle chez le prestataire (clé d'idempotence)
  isAdult: boolean;
}

export interface AgeProvider {
  id: string;
  label: string;
  methods: AgeMethod[];
  /** Pays où le prestataire propose ces méthodes (ISO 3166-1 alpha-2). "*" = partout. */
  countries: string[] | "*";
  /** Démarre un contrôle et renvoie l'URL où rediriger l'utilisateur. */
  start(params: { sessionId: string; method: AgeMethod; returnUrl: string }): Promise<{ redirectUrl: string }>;
  /** Valide la réponse du prestataire (webhook ou retour). Doit vérifier sa signature. */
  confirm(request: Request): Promise<AgeCheckResult>;
}

// --- Prestataire de test : ne fonctionne jamais en production -------------
const mockProvider: AgeProvider = {
  id: "mock",
  label: "Test (développement uniquement)",
  methods: ["facial_estimation", "document"],
  countries: "*",
  async start({ sessionId, method, returnUrl }) {
    const url = new URL("/api/age/mock", returnUrl);
    url.searchParams.set("session", sessionId);
    url.searchParams.set("method", method);
    return { redirectUrl: url.toString() };
  },
  async confirm(request) {
    const url = new URL(request.url);
    return {
      provider: "mock",
      method: (url.searchParams.get("method") as AgeMethod) ?? "facial_estimation",
      providerRef: url.searchParams.get("session") ?? crypto.randomUUID(),
      isAdult: true,
    };
  },
};

// --- Yoti : à brancher une fois le contrat signé ----------------------------
// Méthodes visées : estimation faciale (selfie supprimé après analyse),
// Age Token réutilisable, document vérifié par Yoti. Seul le résultat 18+ nous parvient.
const yotiProvider: AgeProvider = {
  id: "yoti",
  label: "Yoti",
  methods: ["facial_estimation", "age_token", "document"],
  countries: "*",
  async start() {
    throw new Error("Yoti n'est pas encore configuré (YOTI_SDK_ID / clé manquants).");
  },
  async confirm() {
    throw new Error("Yoti n'est pas encore configuré.");
  },
};

export function listProviders(): AgeProvider[] {
  const providers: AgeProvider[] = [yotiProvider];
  if (isMockAllowed()) providers.unshift(mockProvider);
  return providers;
}

export function getProvider(id: string): AgeProvider | undefined {
  return listProviders().find((p) => p.id === id);
}

export function isMockAllowed(): boolean {
  return process.env.NODE_ENV !== "production" && process.env.AGE_MOCK_PROVIDER === "true";
}

// --- Preuve de majorité côté navigateur -------------------------------------
// Cookie HttpOnly signé. La source de vérité reste la table `age_verifications`;
// le cookie évite seulement une requête en base à chaque page.

export const AGE_COOKIE = "age_proof";

export interface AgeProof {
  v: 1;
  ref: string; // providerRef
  exp: number; // epoch secondes
}

function secret(): string {
  const s = process.env.AGE_COOKIE_SECRET;
  if (!s) throw new Error("AGE_COOKIE_SECRET manquant.");
  return s;
}

export function proofTtlSeconds(): number {
  const days = Number(process.env.AGE_PROOF_TTL_DAYS ?? 365);
  return Math.max(1, days) * 24 * 3600;
}

export async function issueProof(result: AgeCheckResult): Promise<string> {
  if (!result.isAdult) throw new Error("Impossible d'émettre une preuve pour un utilisateur non majeur.");
  const proof: AgeProof = { v: 1, ref: result.providerRef, exp: Math.floor(Date.now() / 1000) + proofTtlSeconds() };
  return sign(proof, secret());
}

export async function readProof(token: string | undefined): Promise<AgeProof | null> {
  const proof = await verify<AgeProof>(token, secret());
  if (!proof || proof.v !== 1 || proof.exp < Date.now() / 1000) return null;
  return proof;
}
