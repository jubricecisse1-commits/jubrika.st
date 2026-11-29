// Module de paiement multi-prestataires.
// Règle : le navigateur ne décide jamais d'un accès. Seul un webhook dont la
// signature est vérifiée crée un paiement, puis un droit (entitlement).

export type PaymentProviderId = "ccbill" | "segpay" | "mobile_money";

export type Purchase =
  | { kind: "platform_premium"; plan: "monthly" | "yearly" }
  | { kind: "creator"; creatorId: string }
  | { kind: "video"; videoId: string }
  | { kind: "course"; courseId: string };

export interface PaymentEvent {
  provider: PaymentProviderId;
  providerTxnRef: string; // clé d'idempotence (UNIQUE en base)
  userId: string;
  status: "succeeded" | "failed" | "refunded" | "chargeback";
  amountCents: number;
  currency: string;
  purchase: Purchase;
  providerSubRef?: string;
  periodEnd?: Date;
}

export interface PaymentProvider {
  id: PaymentProviderId;
  label: string;
  /** Pays où l'utilisateur peut payer avec ce moyen. */
  countries: string[] | "*";
  createCheckout(params: { userId: string; purchase: Purchase; returnUrl: string }): Promise<{ redirectUrl: string }>;
  /** Vérifie la signature du webhook puis le traduit en événement neutre. */
  parseWebhook(request: Request): Promise<PaymentEvent>;
}

function notConfigured(id: PaymentProviderId, label: string, countries: string[] | "*"): PaymentProvider {
  const fail = async (): Promise<never> => {
    throw new Error(`${label} n'est pas encore configuré.`);
  };
  return { id, label, countries, createCheckout: fail, parseWebhook: fail };
}

// Cartes bancaires, prestataires spécialisés adulte (contrat marchand requis).
const ccbill = notConfigured("ccbill", "CCBill", "*");
const segpay = notConfigured("segpay", "Segpay", "*");
// Mobile Money (Orange Money, MTN MoMo) via un agrégateur à sélectionner.
const mobileMoney = notConfigured("mobile_money", "Mobile Money", ["CM", "CI", "SN", "BF", "ML", "BJ", "TG", "GA", "CG", "CD"]);

const providers: PaymentProvider[] = [ccbill, segpay, mobileMoney];

export function providersForCountry(country: string | undefined): PaymentProvider[] {
  return providers.filter((p) => p.countries === "*" || (country !== undefined && p.countries.includes(country)));
}

export function getPaymentProvider(id: string): PaymentProvider | undefined {
  return providers.find((p) => p.id === id);
}

/**
 * Traduit un événement de paiement en droit d'accès.
 * Remboursement / rétrofacturation => le droit est révoqué.
 */
export function entitlementFor(event: PaymentEvent): {
  action: "grant" | "revoke" | "none";
  kind: Purchase["kind"];
  targetId: string | null;
  validUntil: Date | null;
} {
  const p = event.purchase;
  const targetId =
    p.kind === "creator" ? p.creatorId : p.kind === "video" ? p.videoId : p.kind === "course" ? p.courseId : null;
  const recurring = p.kind === "platform_premium" || p.kind === "creator";
  const action = event.status === "succeeded" ? "grant" : event.status === "failed" ? "none" : "revoke";
  return { action, kind: p.kind, targetId, validUntil: recurring ? (event.periodEnd ?? null) : null };
}
