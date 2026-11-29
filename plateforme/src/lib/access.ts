// Contrôle d'accès centralisé : chaque route serveur appelle canWatch / canMessage
// avant de servir un contenu. Le navigateur ne reçoit qu'une URL signée et courte.

export interface Viewer {
  userId: string;
  ageVerified: boolean;
  status: "active" | "suspended" | "banned" | "deleted";
  entitlements: { kind: string; targetId: string | null; validUntil: Date | null; revokedAt: Date | null }[];
}

export interface VideoMeta {
  id: string;
  catalog: "erotic" | "educational";
  creatorId: string | null;
  access: "free" | "premium" | "creator_subscription" | "pay_per_view";
  status: "draft" | "in_review" | "published" | "rejected" | "removed";
}

export type Decision = { allowed: true } | { allowed: false; reason: "age" | "account" | "unpublished" | "payment" };

function has(viewer: Viewer, kind: string, targetId: string | null, now: Date): boolean {
  return viewer.entitlements.some(
    (e) =>
      e.kind === kind &&
      e.targetId === targetId &&
      e.revokedAt === null &&
      (e.validUntil === null || e.validUntil > now),
  );
}

export function canWatch(viewer: Viewer | null, video: VideoMeta, now = new Date()): Decision {
  if (video.status !== "published") return { allowed: false, reason: "unpublished" };
  // Toute la plateforme est 18+ : même le catalogue éducatif.
  if (!viewer || !viewer.ageVerified) return { allowed: false, reason: "age" };
  if (viewer.status !== "active") return { allowed: false, reason: "account" };

  switch (video.access) {
    case "free":
      return { allowed: true };
    case "premium":
      return has(viewer, "platform_premium", null, now) ? { allowed: true } : { allowed: false, reason: "payment" };
    case "creator_subscription":
      return video.creatorId && has(viewer, "creator", video.creatorId, now)
        ? { allowed: true }
        : { allowed: false, reason: "payment" };
    case "pay_per_view":
      return has(viewer, "video", video.id, now) ? { allowed: true } : { allowed: false, reason: "payment" };
  }
}

/** Messagerie Dating : uniquement entre membres ayant matché et sans blocage. */
export function canMessage(params: { isMatch: boolean; blockedEitherWay: boolean; senderActive: boolean }): boolean {
  return params.isMatch && !params.blockedEitherWay && params.senderActive;
}
