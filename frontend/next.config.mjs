/** @type {import('next').NextConfig} */
const nextConfig = {
  // Strict mode açık — React double-render uyarıları
  reactStrictMode: true,

  // API proxy (development'ta CORS sorununu önler)
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/api/:path*`,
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
