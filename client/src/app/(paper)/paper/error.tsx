"use client";

import { ErrorScreen, type ErrorScreenProps } from "@/components/ErrorScreen";

export default function PaperError(props: ErrorScreenProps) {
    return <ErrorScreen {...props} />;
}
