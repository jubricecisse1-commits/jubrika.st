import { NextResponse, type NextRequest } from "next/server";
import { AGE_COOKIE, getProvider, isMockAllowed, issueProof, proofTtlSeconds } from "@/lib/age";
import { safeNext } from "@/lib/safe-next";

// Retour du prestataire de TEST. Désactivé en production (404).
export async function GET(request: NextRequest) {
  if (!isMockAllowed()) return new NextResponse("Not found", { status: 404 });

  const result = await getProvider("mock")!.confirm(request);
  // TODO(base de données) : INSERT INTO age_verifications ... ON CONFLICT (provider, provider_ref) DO NOTHING
  const proof = await issueProof(result);

  const next = safeNext(request.cookies.get("age_next")?.value);
  const res = NextResponse.redirect(new URL(next, request.url), 303);
  res.cookies.set(AGE_COOKIE, proof, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    maxAge: proofTtlSeconds(),
    path: "/",
  });
  res.cookies.delete("age_next");
  return res;
}
