import { listProviders, type AgeMethod } from "@/lib/age";
import { safeNext } from "@/lib/safe-next";

const METHOD_LABELS: Record<AgeMethod, { title: string; hint: string }> = {
  facial_estimation: { title: "Estimation par selfie", hint: "Sans pièce d'identité. Le selfie est supprimé après l'analyse." },
  age_token: { title: "Jeton 18+ existant", hint: "Réutilisez une preuve de majorité déjà obtenue." },
  mobile_operator: { title: "Opérateur mobile", hint: "Sans selfie, selon la disponibilité dans votre pays." },
  bank: { title: "Banque", hint: "Sans selfie, selon la disponibilité dans votre pays." },
  document: { title: "Pièce d'identité", hint: "Vérifiée par un tiers. Nous ne recevons jamais le document." },
};

export default async function AgeVerificationPage({
  searchParams,
}: {
  searchParams: Promise<{ next?: string; error?: string }>;
}) {
  const { next, error } = await searchParams;
  const providers = listProviders();

  return (
    <main>
      <span className="badge">Réservé aux adultes</span>
      <h1>Confirmez que vous avez 18 ans ou plus</h1>
      <p className="lead">
        Un prestataire indépendant nous confirme uniquement que vous êtes majeur. Nous ne recevons ni votre nom, ni votre
        date de naissance, ni votre document.
      </p>
      {error && <p className="error" role="alert">La vérification n&apos;a pas abouti. Essayez une autre méthode.</p>}

      {providers.map((p) => (
        <form key={p.id} method="post" action="/api/age/start" className="methods">
          <input type="hidden" name="provider" value={p.id} />
          <input type="hidden" name="next" value={safeNext(next)} />
          <span className="badge">{p.label}</span>
          {p.methods.map((m) => (
            <button key={m} className="method" type="submit" name="method" value={m}>
              {METHOD_LABELS[m].title}
              <small>{METHOD_LABELS[m].hint}</small>
            </button>
          ))}
        </form>
      ))}

      <p className="note">
        Une simple case « J&apos;ai plus de 18 ans » ne suffit pas pour un site adulte : une vérification réelle est
        obligatoire. Si vous avez moins de 18 ans, quittez ce site.
      </p>
    </main>
  );
}
