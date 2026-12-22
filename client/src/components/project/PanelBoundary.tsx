"use client";

import { Component, ReactNode } from "react";
import { Button } from "@/components/ui/button";

interface PanelBoundaryProps {
    // Used in the notice, e.g. "paper reader".
    label: string;
    // Closes the panel. Parts of the page that cannot be closed leave it out.
    onDismiss?: () => void;
    // False while the panel is hidden: a hidden panel shows no notice, and opening it again is a fresh attempt.
    shown?: boolean;
    className?: string;
    children: ReactNode;
}

// Keeps a crash inside the part that crashed. Next.js's own error pages sit above the project
// layout, so without this a crash beside the page would unmount the investigation and lose its unsaved edits.
export class PanelBoundary extends Component<PanelBoundaryProps, { failed: boolean }> {
    state = { failed: false };

    static getDerivedStateFromError() {
        return { failed: true };
    }

    componentDidCatch(error: Error) {
        console.error(error);
    }

    componentDidUpdate(previous: PanelBoundaryProps) {
        if (this.state.failed && previous.shown === false && this.props.shown !== false) this.setState({ failed: false });
    }

    render() {
        const { label, onDismiss, shown = true, className = "m-2", children } = this.props;
        if (!this.state.failed) return children;
        if (!shown) return null;
        return (
            <div role="alert" data-panel-notice="crashed" className={`${className} max-w-sm rounded-lg border bg-background p-4 text-sm`}>
                <p>The {label} stopped working. Your unsaved work in this project is still here.</p>
                <div className="mt-3 flex gap-2">
                    <Button size="sm" onClick={() => this.setState({ failed: false })}>Try again</Button>
                    {onDismiss && <Button size="sm" variant="ghost" onClick={onDismiss}>Close</Button>}
                </div>
            </div>
        );
    }
}
