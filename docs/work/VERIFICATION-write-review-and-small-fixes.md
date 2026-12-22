# Verification: Write tells the truth about imported text, and five small fixes

Intent: `INTENT-write-review-and-small-fixes.md`. Date: 2026-12-22. Not released.

## How it was tested

The production client image was built and run on this machine. Two kinds of browser test ran against it:

- The repository's own checks (`client/scripts/check-*.cjs`), assertions unchanged.
- A walk-through with the owner's capstone bundle and the real investigation routes on a throwaway local Postgres. It is not in the repository, because the bundle is private.

## Results

| Check | Result |
|---|---|
| Import preview of the bundle | 6 claims, 20 findings |
| Write after the import is saved | 72 paragraphs "Not reviewed yet", 0 "Evidence changed", 12 tables shown, no raw table or bold symbols |
| One press on a section of 4 paragraphs | One save with those 4 ids; the section's button goes; the count reads 68 |
| Stored text after displaying and reviewing | Identical to the bundle, all 72 paragraphs |
| Opening a table for editing, typing, leaving | The stored text appears, the field stays open while typing, the table returns |
| Typing `**bold**` in a plain paragraph | The field stays open |
| Destinations inside the bar | 360, 390, 1440 and 1920 px; beside an open paper at 1440 px (348 px bar) and 1920 px |
| Tab names | Right in the server's HTML, after a fresh load, and after navigation |
| A project view whose code fails to load, with unsaved work | The notice shows, the bar stays, Save sends the edit, another view opens |
| Type check, lint, unit scripts | Pass; `test-markdown-text.cjs` is new |

## `check-flow.cjs` depends on the speed of the machine

It failed here on this change, on the interface before it, and on a plain `next build` and `next start`. It expects one project request when a card is hovered and pressed, and it holds each response for 300 ms. When the press lands later than that, the workspace refreshes the project by design and the count is 2. With 2,500 ms in a scratch copy and every assertion intact, all three runs pass. The check in the repository is unchanged.

## Not tested

- The names of the PDF toolbar buttons in a browser: the test paper has no PDF.
- The live site. Nothing was released.

## Known limits

- Beside an open paper at 1440 px the bar takes three rows (110 px), with Discuss on a row of its own.
- A figure in the manuscript shows as "[Image: …]" on Write, as in the folded reader.
