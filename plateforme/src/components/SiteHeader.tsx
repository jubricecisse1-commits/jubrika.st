import Link from "next/link";
import { UNIVERSES } from "./universes";

export function SiteHeader() {
  return (
    <header className="top">
      <nav aria-label="Univers">
        <Link href="/" className="brand">Plateforme</Link>
        {UNIVERSES.map((u) => (
          <Link key={u.href} href={u.href}>{u.title}</Link>
        ))}
      </nav>
    </header>
  );
}
