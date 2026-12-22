# Fix what a second review found in the build and interface commits

Date: 2026-12-23. Three reviewers read commits `c35cb256` and `781a44ae` after they were pushed. A second reader confirmed each of their 17 findings. Two are older than those commits and could cost the reader work; the others are small.

## In scope

1. **A refused review no longer blocks saving.** The server refuses a review whose evidence is not current. The client used to send that review again with every later save, and each one was refused. A refused review is now dropped and its reason shown, and other edits still save. Write offers a review only where the server can accept it, and otherwise links to the evidence that has to be settled.
2. **A crash beside the page keeps unsaved work.** The header, the list of papers, the bar and the side panels each keep their own crash. Before, one of them took the whole project down with its unsaved edits.
3. **Write.** Text that formatting would change (`2*3*4`, `__init__`, LaTeX, link definitions, `a<b and c>d`) stays in the ordinary field. The first press after editing a formatted paragraph lands. A double press sends one review. Near-Markdown text can no longer freeze the page.
4. **Names and failures.** A screen reader hears the new view's name. Tables, charts and audio pages have names. The "Account Suspended" screen has a name. A failed download offers a reload. The project error page mentions unsaved work only when there is some. Discuss says when the question could not be loaded. Short descriptions keep `p < 0.05` and `[R1] [R2]`.
5. **Build command.** `build backend client` builds all four images. `build cloud client` is refused; it used to build every image. A failed push says that the tag may be mixed.

## Out of scope

- Any server change, any change to a stored manuscript, and a release.
