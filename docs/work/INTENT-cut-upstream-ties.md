# Cut the ties to the original Open Paper and rename the fork to Zetesis

Owner request, 2026-12-21: "since forking the original openpapers, ive introduced significant changes since. i need to rename to my own". Asked how far the rename goes, the owner chose "App and upstream ties". Asked about the original project's public pages, the owner chose "Remove them". The new name was not chosen when this record was first written. Later the same day the owner chose it and widened the task: "ok zetesis works for me. proceed with full end-to-end changeup until prod deployment incl mcp's and connections". The rename section below was added then.

## Outcome

The running application and the code that ships no longer point at the original project: no request to its hosts, no address of its people, no page that speaks for it. The licence and the credit to the original authors stay.

## In scope

Client:

- Remove the Plausible tag (`data-domain="openpaper.ai"`) and the Google Ads tag (`AW-17815378235`) from every layout. Both report to accounts of the original project.
- Remove the original project's pages: the landing page (`/home`), pricing (`/pricing`), the blog with the manifesto and the changelog (`/blog`), and About (`/about`), with their content files, the landing component, the blog toast, the blog metadata script and the university logos.
- Redirect the removed addresses, so a saved link and the remaining "Upgrade" links do not end on an error page. A signed-out visitor goes to `/login`.
- Remove the images loaded from `assets.khoj.dev` and the image permission for that host and for `openpaper.ai`.
- Point the source and issue links at this fork's public repository, from one constant. Keep a source link where a signed-in person sees it (AGPL-3.0, section 13).
- Remove the contact addresses of the original project's people.

Server:

- Remove the marketing emails (welcome, tips, design principles), the mailing-list signup, and the email that sends a new user's onboarding answers to the original project's founder.
- Take the sender and the reply address of the remaining emails from the environment (`MAIL_FROM_ADDRESS`, `MAIL_REPLY_TO`). With no sender set, no email is sent. Today the deploy has no Resend key, so no email is sent either way.
- Remove the original project's addresses, links and hosted logo from the remaining templates and messages, and the founder's signature from the remaining texts.
- No default that names the original project in `ROOT_EMAIL` or the Crossref contact.

Repository:

- A notice at the top of `README.md`: a modified fork, since which date, under which licence (AGPL-3.0, section 5).

## The rename, added after the owner chose the name

- The visible name is Zetesis: page titles, the header, sign-in, the name shown beside an assistant's annotation, the emails that remain, error messages, the name the MCP server reports to a connected assistant, the name given to Zotero, and the `User-Agent` of outgoing requests.
- A new mark, a zeta in a circle, replaces the original logo (`client/public/zetesis.svg`, `icon.svg`). It is a placeholder the owner can replace.
- The page description is new. The original tagline is removed.
- `README.md` is rewritten for Zetesis, with the credit to Open Paper and the list of what the fork changed.
- The terms of service and the privacy policy named Khoj Inc. as the operator. Under the new name that statement would be false, so the two pages are removed. The sign-in page states instead that this is a private instance and a modified version of Open Paper under the AGPL-3.0, with a link to the source. The owner did not name these pages; this is reported for the owner to confirm.
- Release to production through `deploy/deploy.sh`, as the owner asked.

## Out of scope

- The subscription, billing and referral code. Its "Upgrade" links stay and land on the home page. Removing that system is separate work.
- Cloud resources (project `openpaper-sammatuba`, the bucket, the Cloud Run services), saved format names (`openpaper/investigation`, `openpaper/reading`), the id seeds, browser storage keys, `OPENPAPER_*` variables, the binding file names, the repository and folder name, and the dated records in `docs/work`.
- `server/evals`, the original project's benchmark and its paper. The name there is theirs.
- The name of the connector as ChatGPT or Claude shows it, and the name on Google's sign-in consent screen. Both are set in those services by the owner.
- `LICENSE` is not changed.

## Constraints

- A branch off `master`, merged for the release. No change to the repository's settings on GitHub.
- The open `.meos` changes stay as they are.
- No behaviour of the research pages changes.

## Failure cases

- A removed address is opened: a redirect, not an error page.
- An email function runs with no sender set: it logs and returns without calling the provider, and the caller carries on.
- `ROOT_EMAIL` is unset: an alert to the administrator is skipped and logged.

## Checks

1. `git grep` for `khoj`, `openpaper.ai`, `plausible`, `googletagmanager` and `AW-` over `client/src`, `client/next.config.ts`, `server/app` and `jobs`: no hit outside the credit lines. `git grep` for `Open Paper` outside `docs/work`, `docs/prototypes`, `server/evals` and `LICENSE`: credit lines only.
2. Client: `tsc --noEmit`, the lint, the unit scripts (`test:textfold`) and a production build.
3. Server: the modules that were edited import, and the tests that touch sign-in and email pass.
4. The redirects answer on a local production server: `/home`, `/pricing`, `/blog`, `/blog/manifesto`, `/about`, `/tos`, `/privacy`.
5. After the release: the live sign-in page shows the new name and no analytics tag, and the MCP endpoint answers.
