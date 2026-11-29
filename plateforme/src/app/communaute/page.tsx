import { UniversePlaceholder } from "@/components/UniversePlaceholder";
export default function Page() {
  return <UniversePlaceholder title="Communauté" items={[
    "Groupes publics et privés",
    "Publications, commentaires et réactions",
    "Questions anonymes (anonymes pour les membres, pas pour la modération)",
    "Signalement en un clic",
  ]} />;
}
