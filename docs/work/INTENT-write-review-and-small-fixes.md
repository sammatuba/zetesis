# Make Write truthful about imported text, and fix five small faults

Owner request, 2026-12-22: "let's focus on the app improvements and the ui/ux", then "go ahead" for the first batch below.

## Why

A manuscript imported whole showed "Evidence changed — review needed" on every paragraph. No evidence had changed: the server asks for a review of any imported paragraph nobody has reviewed. The reader had to clear them one at a time, and tables and bold text showed as raw symbols.

## In scope

1. **Write.** An imported paragraph nobody has reviewed says "Not reviewed yet". A real evidence change keeps its wording and its button. One press per section marks the imported paragraphs that cite no evidence; a paragraph that cites evidence is reviewed on its own, because that review also accepts the evidence as it now stands. A paragraph with Markdown reads as formatted text and opens for editing on a press. Reading or opening it never changes the stored text.
2. **Discuss.** It shows the question saved on the Overview, and the question in the brief only when there is none. A research task sends that question too.
3. **Project tabs.** Every destination is in sight at any width of the bar, including beside an open paper.
4. **Project lists.** An untitled project has a name to press. A description reads as plain text.
5. **Names and failures.** The browser tab names the page. Icon buttons and library checkboxes have names. A crash shows a page with a way back, and inside a project it keeps unsaved work.

## Out of scope

- Any server change, and any change to a stored manuscript.
- A source kind for the owner's own results, and compact Evidence rows: both wait for the owner's decision.
- Another guided page (`STRATEGY-reading-first.md`).
- A release.

## Checks

1. With an imported manuscript of 72 paragraphs, none says that evidence changed, and one press sends exactly the uncited paragraphs of that section.
2. Tables and bold text show formatted; opening one gives the stored text unchanged; typing Markdown into a plain paragraph does not close the field.
3. All six destinations are inside the bar at 360, 390, 1440 and 1920 pixels, with and without an open paper.
4. The tab name is right after a fresh load and after navigation.
5. The existing browser checks and unit scripts pass, with their assertions unchanged.
