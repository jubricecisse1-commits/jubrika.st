import { NextResponse, type NextRequest } from "next/server";
import { AGE_COOKIE, readProof } from "@/lib/age";

// Pages accessibles sans preuve de majorité.
const PUBLIC_PATHS = ["/verification-age", "/api/age/"];

export async function proxy(request: NextRequest) {
  const { pathname, search } = request.nextUrl;
  if (PUBLIC_PATHS.some((p) => pathname === p || pathname.startsWith(p))) return NextResponse.next();

  const proof = await readProof(request.cookies.get(AGE_COOKIE)?.value);
  if (proof) return NextResponse.next();

  const url = request.nextUrl.clone();
  url.pathname = "/verification-age";
  url.search = "";
  url.searchParams.set("next", pathname + search);
  return NextResponse.redirect(url);
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico|robots.txt).*)"],
};
