// Every pattern here runs on text of up to 10,000 characters while someone types, so each
// one is bounded or stays on its line: none may backtrack across the whole text.
const LINK = /!?\[([^\[\]\n]{1,500})\]\([^()\s]{1,2000}(?:[ \t][^()\n]{0,500})?\)/;
const CODE = /^[ \t]{0,3}(`{3,}|~{3,})[^\n]*\n[\s\S]*?(?:^[ \t]{0,3}\1[ \t]*$|$(?![\s\S]))|`[^`\n]+`/gm;

// Syntax a reader would see as stray symbols: tables, headings, lists, quotes, code,
// bold or italic text, links. Prose without any of it needs no formatted display.
const SYNTAX = [
    /^[ \t]*\|.*\|[ \t]*$/m,
    /^[ \t]{0,3}#{1,6}[ \t]+\S/m,
    /^[ \t]*(?:[-*+]|\d{1,3}[.)])[ \t]+\S/m,
    /^[ \t]{0,3}>[ \t]?\S/m,
    /`[^`\n]+`|^[ \t]{0,3}(?:```|~~~)/m,
    /\*\*[^*\n]+\*\*|(?<![\w*])\*[^\s*][^*\n]*\*(?![\w*])/,
    LINK,
    /<https?:\/\/[^>\s]{1,2000}>/,
];

// Text that formatting would change or drop rather than decorate. A paragraph with any of it
// outside code keeps the ordinary field, which shows every stored character.
const LITERAL = [
    /\w\*+\w/, // 2*3*4 would lose its signs
    /(?<!\w)__\w+__(?!\w)/, // __init__ would turn bold
    /\\[^\w\s|]|\$[^$\n]*[\\_^][^$\n]*\$/, // LaTeX and escaped symbols would lose their backslashes
    /^[ \t]{0,3}\[[^\]\n]{1,500}\]:[ \t]*\S/m, // a link definition is not displayed at all
    /<(?!https?:\/\/)[a-z!/?][^<>]*>/i, // read as an HTML tag, and dropped
];

export function hasMarkdown(text: string): boolean {
    if (!SYNTAX.some(pattern => pattern.test(text))) return false;
    // The closing ** of bold text may touch a word: that is formatting, not a product.
    const prose = text.replace(CODE, " ").replace(/\*\*[^*\n]+\*\*/g, " ");
    return !LITERAL.some(pattern => pattern.test(prose));
}

/** One line of plain text for a list row or a tooltip. Drops symbols only where they are formatting. */
export function plainExcerpt(markdown: string | null | undefined, limit = 240): string {
    if (!markdown) return "";
    const text = markdown.slice(0, limit * 8)
        .replace(/^[ \t]*(?:`{3,}|~{3,}).*$/gm, "")
        .replace(/^[ \t]*\|?(?:[ \t]*:?-{3,}:?[ \t]*\|?)+[ \t]*$/gm, "")
        .replace(/^[ \t]*\|(.*)\|[ \t]*$/gm, (_, row: string) => row.replace(/\|/g, " "))
        .replace(/^[ \t]{0,3}#{1,6}[ \t]+/gm, "")
        .replace(/^[ \t]*(?:[-*+]|\d{1,3}[.)])[ \t]+/gm, "")
        .replace(/^[ \t]{0,3}>[ \t]?/gm, "")
        .replace(new RegExp(LINK, "g"), "$1")
        .replace(/<(https?:\/\/[^>\s]{1,2000})>/g, "$1")
        .replace(/<\/?(?:a|b|br|code|div|em|h[1-6]|hr|i|img|li|ol|p|span|strong|sub|sup|table|tbody|td|th|thead|tr|u|ul)(?:\s[^<>]*)?\/?>/gi, " ")
        .replace(/`([^`\n]+)`/g, "$1")
        .replace(/\*\*([^*\n]+)\*\*/g, "$1")
        .replace(/(?<![\w*])\*([^\s*][^*\n]*)\*(?![\w*])/g, "$1")
        .replace(/\s+/g, " ").trim();
    return text.length > limit ? `${text.slice(0, limit).trimEnd()}…` : text;
}

export function projectName(title: string | null | undefined): string {
    return title?.trim() || "Untitled project";
}
