/** @type {import('next').NextConfig} */
const nextConfig = {
  // Strict mode açık — React double-render uyarıları
  reactStrictMode: true,

  // API proxy — tüm /api/* isteklerini backend'e yönlendirir
  // BACKEND_URL: server-only (Vercel dashboard'da ekle, NEXT_PUBLIC_ prefix yok)
  // NEXT_PUBLIC_API_URL: fallback (zaten Vercel'de varsa yeterli)
  async rewrites() {
    const backendUrl =
      process.env.BACKEND_URL ||
      process.env.NEXT_PUBLIC_API_URL ||
      'http://localhost:8000';
    return [
      {
        source: "/api/:path*",
        destination: `${backendUrl}/api/:path*`,
      },
    ];
  },

  // Image optimization — Supabase storage
  images: {
    remotePatterns: [
      {
        protocol: "https",
        hostname: "*.supabase.co",
      },
    ],
  },
};

export default nextConfig;
