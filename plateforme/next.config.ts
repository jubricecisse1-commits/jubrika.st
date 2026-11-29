import type { NextConfig } from "next";

const securityHeaders = [
  { key: "X-Frame-Options", value: "DENY" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "no-referrer" },
  { key: "Permissions-Policy", value: "camera=(self), microphone=(), geolocation=()" },
  { key: "Strict-Transport-Security", value: "max-age=63072000; includeSubDomains; preload" },
  // Contenus adultes : on demande aux moteurs de ne rien indexer.
  { key: "X-Robots-Tag", value: "noindex, nofollow, noarchive" },
  // Étiquette RTA reconnue par les logiciels de contrôle parental.
  { key: "Rating", value: "RTA-5042-1996-1400-1577-RTA" },
];

const nextConfig: NextConfig = {
  poweredByHeader: false,
  async headers() {
    return [{ source: "/:path*", headers: securityHeaders }];
  },
};

export default nextConfig;
