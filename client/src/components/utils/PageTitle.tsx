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

// A project's views, by the part of the address after the project. The view comes first in the
// name: a browser tab shows only the start of it.
const VIEWS: Record<string, string> = {
    overview: "Overview", read: "Read", evidence: "Evidence", draft: "Write",
    discuss: "Discuss", conversations: "Discuss", past: "Discuss",
    tables: "Data table", charts: "Chart", audio: "Audio overview",
};

// Worked out while rendering, not in an effect: a screen reader announces the title as soon as the
// page changes, and must not hear the previous view's.
function pageName(pathname: string, published: ReturnType<typeof usePageName>): string | undefined {
    const known = published && (pathname === published.path || pathname.startsWith(`${published.path}/`)) ? published.name : undefined;
    const [, area, project, view] = pathname.split("/");
    if (area === "projects" && project && project !== "create") {
        return [view ? VIEWS[view] : "Canvas", known ?? "Project"].filter(Boolean).join(" · ");
    }
    return known ?? (pathname === "/projects" ? "Projects" : TITLES.find(([path]) => pathname === path || pathname.startsWith(`${path}/`))?.[1]);
}

// The browser tab's name. The layouts set no metadata title: Next.js would write it after this one.
export function PageTitle() {
    const pathname = usePathname();
    const name = pageName(pathname, usePageName());
    return <title>{name ? `${name} · Zetesis` : "Zetesis"}</title>;
}
