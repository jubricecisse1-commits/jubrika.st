import Link from "next/link";
import { SiteHeader } from "@/components/SiteHeader";
import { UNIVERSES } from "@/components/universes";

export default function Home() {
  return (
    <>
      <SiteHeader />
      <main>
        <span className="badge">18+ · Expérience privée</span>
        <h1>Un compte. Quatre univers.</h1>
        <p className="lead">
          Découvrir, rencontrer, apprendre et échanger, sous pseudonyme. Votre majorité est vérifiée sans que nous
          connaissions votre identité.
        </p>
        <div className="grid">
          {UNIVERSES.map((u) => (
            <Link key={u.href} href={u.href} className="card">
              <h2>{u.title}</h2>
              <p>{u.text}</p>
            </Link>
          ))}
        </div>
      </main>
    </>
  );
}
