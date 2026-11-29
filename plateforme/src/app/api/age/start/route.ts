import { NextResponse } from "next/server";
import { getProvider, type AgeMethod } from "@/lib/age";
import { safeNext } from "@/lib/safe-next";

export async function POST(request: Request) {
  const form = await request.formData();
  const provider = getProvider(String(form.get("provider") ?? ""));
  const method = String(form.get("method") ?? "") as AgeMethod;
  const next = safeNext(String(form.get("next") ?? "/"));
  const back = new URL("/verification-age", request.url);
  back.searchParams.set("next", next);

  if (!provider || !provider.methods.includes(method)) {
    back.searchParams.set("error", "1");
    return NextResponse.redirect(back, 303);
  }

  try {
    const returnUrl = new URL("/", request.url);
    const { redirectUrl } = await provider.start({ sessionId: crypto.randomUUID(), method, returnUrl: returnUrl.toString() });
    const res = NextResponse.redirect(redirectUrl, 303);
    // Mémorise la page demandée le temps du contrôle.
    res.cookies.set("age_next", next, { httpOnly: true, sameSite: "lax", secure: process.env.NODE_ENV === "production", maxAge: 900, path: "/" });
    return res;
  } catch (err) {
    console.error(JSON.stringify({ event: "age_start_failed", provider: provider.id, error: String(err) }));
    back.searchParams.set("error", "1");
    return NextResponse.redirect(back, 303);
  }
}
