import removeMd from "remove-markdown";

// Syntax a reader would see as stray symbols: tables, headings, lists, quotes, code,
// bold or italic text, links. Prose without any of it needs no formatted display.
const SYNTAX = [
    /^\s*\|.*\|\s*$/m,
    /^\s{0,3}#{1,6}\s+\S/m,
    /^\s*(?:[-*+]|\d{1,3}[.)])\s+\S/m,
    /^\s{0,3}>\s?\S/m,
    /`[^`\n]+`|^\s{0,3}(?:```|~~~)/m,
    /\*\*[^*\n]+\*\*|(?<![\w*])\*[^\s*][^*\n]*\*(?![\w*])/,
    /\[[^\]\n]+\]\([^)\s]+[^)]*\)|<https?:\/\/[^>\s]+>/,
];

export function hasMarkdown(text: string): boolean {
    return SYNTAX.some(pattern => pattern.test(text));
}

/** One line of plain text for a list row or a tooltip. */
export function plainExcerpt(markdown: string | null | undefined, limit = 240): string {
    if (!markdown) return "";
    const text = removeMd(markdown.slice(0, limit * 8)).replace(/\s+/g, " ").trim();
    return text.length > limit ? `${text.slice(0, limit).trimEnd()}…` : text;
}

export function projectName(title: string | null | undefined): string {
    return title?.trim() || "Untitled project";
}
