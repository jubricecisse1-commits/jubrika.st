import type { Metadata, Viewport } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Plateforme — 18+",
  description: "Plateforme privée réservée aux adultes.",
  robots: { index: false, follow: false },
};

export const viewport: Viewport = { themeColor: "#0b0a0c", width: "device-width", initialScale: 1 };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="fr">
      <body>{children}</body>
    </html>
  );
}
