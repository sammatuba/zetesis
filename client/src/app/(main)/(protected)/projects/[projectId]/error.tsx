"use client";

import { ErrorScreen, type ErrorScreenProps } from "@/components/ErrorScreen";

// Below the project layout, so the investigation stays in memory: Save and the
// download of unsaved work in the bar above keep working when one view fails.
export default function ProjectViewError(props: ErrorScreenProps) {
    return <ErrorScreen {...props} note="Your unsaved work in this project is still here. Save it with the button above, or open another view." />;
}
