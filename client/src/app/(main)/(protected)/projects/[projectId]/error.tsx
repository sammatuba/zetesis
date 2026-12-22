"use client";

import { ErrorScreen, type ErrorScreenProps } from "@/components/ErrorScreen";
import { useInvestigation } from "@/components/project/InvestigationProvider";

// Below the project layout, so the investigation stays in memory: Save and the
// download of unsaved work in the bar above keep working when one view fails.
export default function ProjectViewError(props: ErrorScreenProps) {
    const { dirty } = useInvestigation();
    return <ErrorScreen {...props} note={dirty ? "Your unsaved changes to the question, claims, findings and manuscript are still here. Save them with the button above first." : undefined} />;
}
