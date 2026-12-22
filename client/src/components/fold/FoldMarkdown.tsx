import { memo } from "react";
import Markdown from "react-markdown";
import type { Components, Options } from "react-markdown";
import remarkGfm from "remark-gfm";
import { cn } from "@/lib/utils";

// Source Markdown never loads a remote image or runs markup: react-markdown
// drops raw HTML and unsafe URL schemes, and images become their description.
const components: Components = {
    img: ({ alt }) => <span>[Image: {alt || "source figure"}]</span>,
    // `id` carries footnote anchors. The generated describedby attribute is dropped with the
    // heading id below: both are the same in every paragraph that has a footnote.
    a: ({ href, title, id, children }) => href
        ? <a id={id} href={href} title={title} {...(href.startsWith("#") ? {} : { target: "_blank", rel: "noopener noreferrer" })}>{children}</a>
        : <span id={id} title={title}>{children}</span>,
    h2: ({ id, className, children }) => <h2 id={id === "footnote-label" ? undefined : id} className={className}>{children}</h2>,
};
// One ~ means "about" in research prose; only ~~ strikes text out.
const plugins: Options["remarkPlugins"] = [[remarkGfm, { singleTilde: false }]];

// `prefix` keeps footnote anchors of different paragraphs apart.
export const FoldMarkdown = memo(function FoldMarkdown({ text, prefix, className }: { text: string; prefix: string; className?: string }) {
    return (
        <div className={cn("prose prose-sm dark:prose-invert max-w-none break-words [overflow-wrap:anywhere] prose-p:my-1.5 prose-pre:overflow-x-auto [&_table]:block [&_table]:overflow-x-auto", className)}>
            <Markdown remarkPlugins={plugins} remarkRehypeOptions={{ clobberPrefix: `${prefix}-` }} components={components}>{text}</Markdown>
        </div>
    );
});
