import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

const publicRoutes = ["/", "/auth/login", "/auth/register", "/api/auth", "/api/prices", "/api/market"];

export function middleware(request: NextRequest) {
    const { pathname } = request.nextUrl;

    // Allow public routes
    if (publicRoutes.some((route) => pathname.startsWith(route))) {
        return NextResponse.next();
    }

    // Allow static files and API routes
    if (pathname.startsWith("/_next") || pathname.startsWith("/favicon") || pathname.includes(".")) {
        return NextResponse.next();
    }

    // For now, allow all routes (auth is optional)
    // In production, uncomment below to enforce auth:
    // const token = request.cookies.get("next-auth.session-token");
    // if (!token && !pathname.startsWith("/api")) {
    //   return NextResponse.redirect(new URL("/auth/login", request.url));
    // }

    return NextResponse.next();
}

export const config = {
    matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"],
};
