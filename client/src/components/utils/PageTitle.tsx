"use client";

import { usePathname } from "next/navigation";
import { usePageName } from "@/hooks/useDocumentTitle";

const TITLES: [string, string][] = [
    ["/papers", "Library"],
    ["/projects/create", "New project"],
    ["/discover", "Discover"],
    ["/finder", "Finder"],
    ["/graph", "Citation graph"],
    ["/understand", "Ask"],
    ["/settings", "Settings"],
    ["/login", "Sign in"],
];

// The browser tab's name. The layouts set no metadata title: Next.js would write it after this one.
export function PageTitle() {
    const pathname = usePathname();
    const page = usePageName();
    const name = page ?? (pathname === "/projects" ? "Projects" : TITLES.find(([path]) => pathname === path || pathname.startsWith(`${path}/`))?.[1]);
    return <title>{name ? `${name} · Zetesis` : "Zetesis"}</title>;
}
