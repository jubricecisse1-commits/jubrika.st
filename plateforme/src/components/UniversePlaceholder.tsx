import { SiteHeader } from "./SiteHeader";

export function UniversePlaceholder({ title, items }: { title: string; items: string[] }) {
  return (
    <>
      <SiteHeader />
      <main>
        <span className="badge">Univers · en construction</span>
        <h1>{title}</h1>
        <p className="lead">Fonctionnalités prévues pour ce module :</p>
        <ul className="lead">
          {items.map((i) => <li key={i}>{i}</li>)}
        </ul>
      </main>
    </>
  );
}
