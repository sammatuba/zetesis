import { useEffect, useSyncExternalStore } from "react";

// The name a page gives its browser tab once it knows what it shows. PageTitle renders it:
// there is one <title>, so nothing overwrites a name that was set earlier.
let current: string | null = null;
const listeners = new Set<() => void>();
const publish = (next: string | null) => {
    current = next;
    listeners.forEach(listener => listener());
};
const subscribe = (listener: () => void) => {
    listeners.add(listener);
    return () => { listeners.delete(listener); };
};

export const usePageName = () => useSyncExternalStore(subscribe, () => current, () => null);

/** Names the browser tab while the calling component is on screen. */
export function useDocumentTitle(title: string | null | undefined) {
    useEffect(() => {
        if (!title) return;
        publish(title);
        return () => publish(null);
    }, [title]);
}
