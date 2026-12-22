import { useEffect, useSyncExternalStore } from "react";

// What a page or the project layout knows about its own name. PageTitle renders it: there is
// one <title>, so nothing overwrites a name that was set earlier. `path` says where the name
// holds, because it is published after the page has rendered and the reader may have moved on.
interface PageName { name: string; path: string }

let current: PageName | null = null;
const listeners = new Set<() => void>();
const publish = (next: PageName | null) => {
    current = next;
    listeners.forEach(listener => listener());
};
const subscribe = (listener: () => void) => {
    listeners.add(listener);
    return () => { listeners.delete(listener); };
};

export const usePageName = () => useSyncExternalStore(subscribe, () => current, () => null);

/** Names the browser tab on `path` and below it while the calling component is on screen. */
export function useDocumentTitle(name: string | null | undefined, path: string) {
    useEffect(() => {
        if (!name) return;
        publish({ name, path });
        return () => publish(null);
    }, [name, path]);
}
