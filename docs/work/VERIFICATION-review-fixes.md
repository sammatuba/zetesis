# Verification: fixes of the review of the build and interface commits

Intent: `INTENT-review-fixes.md`. Date: 2026-12-23. Not released.

The browser checks ran against a production build of the client on this machine, with a simulated API. No account and no live project was used.

## Existing browser checks

| Check | Result |
|---|---|
| Eight of the ten checks for these pages | Pass as written |
| `project-research-overview` | Misses its time limits with these fixes and without them. A copy with longer waits passes every step in both versions |
| `canvas` | One full pass at desktop width, in a copy with longer waits. Run side by side, both versions stopped at the same later step. No full pass at phone width |
| `flow` | No clean pass. Run side by side three times, both versions stopped at the same step each time |

The machine was overloaded during the last three (load above 50 on 8 processors). They need a run on a quiet machine.

## A walk through the browser import

The changed browser import ran against the real server routes on a temporary local database. The stored text was identical to the bundle. One press marked the four imported paragraphs of a section as reviewed. After a simulated failure to download the Discuss page, the bar stayed and the unsaved edit was saved.

## Unit checks

`client/scripts/test-markdown-text.cjs`, `test-investigation-provider.cjs` and `test-investigation.cjs` have new cases for the refused review, the text that formatting would change, and the near-Markdown text that froze the page.

## Not tested

- The fixes against the live service.
- An upload of images with the changed build command. It ran with stand-in tools only.
