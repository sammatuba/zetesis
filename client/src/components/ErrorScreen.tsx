"use client";

import { useEffect } from "react";
import Link from "next/link";
import { TriangleAlert } from "lucide-react";
import { Button } from "@/components/ui/button";

export interface ErrorScreenProps {
    error: Error & { digest?: string };
    reset: () => void;
    // What the reader should know about unsaved work on this page.
    note?: string;
}

// A part of the app that failed to download. After a release the old files are gone, so rendering
// again asks for the same missing file: only a new page load gets the current ones.
const missingCode = (error: Error) => error.name === "ChunkLoadError" || /loading (?:css )?chunk|dynamically imported module|importing a module script/i.test(error.message);

export function ErrorScreen({ error, reset, note = "Anything you saved before this is not affected." }: ErrorScreenProps) {
    useEffect(() => { console.error(error); }, [error]);
    const reload = missingCode(error);
    return (
        <div role="alert" className="flex min-h-[60vh] flex-1 items-center justify-center p-6">
            <div className="w-full max-w-md space-y-4">
                <TriangleAlert aria-hidden className="h-6 w-6 text-yellow-700 dark:text-yellow-400" />
                <div className="space-y-1">
                    <h1 className="text-lg font-semibold">{reload ? "Part of this page could not be downloaded" : "This page stopped working"}</h1>
                    <p className="text-sm leading-6 text-muted-foreground">{reload && "The app may have been updated since you opened it, or the connection failed. "}{note}</p>
                </div>
                <div className="flex flex-wrap gap-2">
                    {reload ? <Button size="sm" onClick={() => window.location.reload()}>Reload the page</Button> : <Button size="sm" onClick={reset}>Try again</Button>}
                    <Button asChild size="sm" variant="outline"><Link href="/">Go to Home</Link></Button>
                </div>
                <details className="text-xs text-muted-foreground">
                    <summary className="cursor-pointer">Technical detail</summary>
                    <p className="mt-2 font-mono [overflow-wrap:anywhere]">{error.message || "No message"}{error.digest && ` (${error.digest})`}</p>
                </details>
            </div>
        </div>
    );
}
