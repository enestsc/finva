import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

/**
 * Next.js Middleware — Route Koruma
 * 
 * Korumasız route'lar (auth gerektirmez):
 * - /login
 * - /register
 * - /onboarding/* (kayıt sonrası onboarding akışı)
 * - /_next/* (Next.js asset'leri)
 * - /api/* (API proxy — backend kendi auth'unu yönetir)
 * 
 * Tüm diğer route'lar: access_token cookie gerektirir.
 */

const PUBLIC_ROUTES = [
  "/login",
  "/register",
  "/onboarding",
];

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;

  // Public route kontrolü
  const isPublic = PUBLIC_ROUTES.some(
    (route) => pathname === route || pathname.startsWith(route + "/")
  );

  if (isPublic) {
    return NextResponse.next();
  }

  // Cookie kontrolü
  const accessToken = request.cookies.get("access_token");

  if (!accessToken) {
    // Giriş yapılmamış → login'e yönlendir
    const loginUrl = new URL("/login", request.url);
    loginUrl.searchParams.set("redirect", pathname);
    return NextResponse.redirect(loginUrl);
  }

  return NextResponse.next();
}

export const config = {
  matcher: [
    /*
     * Match all request paths EXCEPT for the ones starting with:
     * - _next/static (static files)
     * - _next/image (image optimization files)
     * - favicon.ico (favicon file)
     */
    "/((?!_next/static|_next/image|favicon.ico).*)",
  ],
};
