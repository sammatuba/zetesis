# Verification: billing, referral and onboarding-survey code removed

Intent: [INTENT-remove-billing.md](INTENT-remove-billing.md). Date: 2026-12-21. On `master`, not released when this record was written.

## How it was made

An assistant working in a separate checkout made the removal in three commits. They were brought onto `master` by cherry-pick, and every check was run again there. One further commit restores a message wording that a browser check reads, and one applies the findings of the review below.

78 files changed in the removal, about 5,000 lines removed, 19 files deleted. No file under `server/migrations` changed and no migration was written; the models and tables for subscriptions, referrals and onboarding stay.

## What changed for a signed-in user

- Sign-in: no referral code field. A new account gets no welcome survey.
- Sidebar: the plan badge reads "Researcher". The usage card and the limit warnings have no upgrade button. The user menu has no referral entry.
- Every limit message keeps its limit and offers no upgrade: home, library, projects, project invitations, chat, Discover, audio overviews, data tables, Add Papers.
- `/subscribed` and `/pricing` redirect to `/`.
- The limits are those of `SELF_HOSTED_PLAN`, which production sets to `researcher`. They do not change.

## Checks on `master`

| Check | Result |
| --- | --- |
| Server suite (placeholder `GEMINI_API_KEY`) | 759 tests pass, 155 skipped. |
| Database-backed suites (`scripts/ci/run_isolated_postgres.py`) | 233 pass, none skipped. |
| `import app.main` with no Stripe key; `import stripe` | The app imports; the package is no longer installed. |
| Client `tsc --noEmit`, lint, unit scripts, production build | Pass. Four lint warnings, all present before. |
| The eleven mocked browser checks (`test:*:browser`) on the production build | 11 of 11 pass. They were not run for the rename earlier the same day. |
| Search of the built client for `stripe`, the original project's hosts and tags, and offer wording | Only the credit line on the sign-in page. |
| `git grep` for `stripe`, `referral`, `/pricing`, `/subscribed`, `Upgrade` over the client, server, jobs and deploy files | The models in `server/app/database/models.py`, and two `alembic upgrade` lines that only match the word. |

New tests: the plan follows `SELF_HOSTED_PLAN` and defaults to `researcher`; the two usage endpoints keep their fields; and `tests/test_billing_removed.py` for the review findings.

One browser check failed on the first run. The removal had changed "Your chat credit limit has been reached" to another wording, and `check-project-workflow` waits for that sentence. The wording was restored. A second failure of the same check was a stale local test server, not the application.

## Independent review

`./meos review --base 575ee130`, report `.meos/reviews/20261221T022956Z.md`, verdict **rework**. The reviewer could not run the database-backed suites or the production build in its sandbox; both were run here. Its findings, all applied:

| Finding | What was done |
| --- | --- |
| The server still sent `welcome=true` for a new account. A client loaded before the release would open the removed survey and stay on it. | The flag is no longer sent. |
| Telemetry still read the subscription row when a PostHog key is set. | The lookup and the two properties are removed. Production sets no PostHog key. |
| The admin interface still offered the subscription and survey rows for editing. | The two views are removed. The tables stay. |
| The storage limit message gave a size held in KB as MB ("3145728 MB"). The fault predates this work. | The message gives "200 MB" or "3 GB". |
| The refusal of a new project lost the number on the way to the client. | The response carries the reason with the number, and the client dialogs show the limit. |
| The work record called the branch unmerged. | `current.json` and this record. |

The fixes were not reviewed a second time.

## Not checked

- A signed-in session on a deployed revision.
- The admin interface in a browser.
- The jobs service with the task removed, beyond an import of its modules.

## Left as found

- The evaluation scripts under `server/evals` seed a subscription row, which now has no effect. That folder is the original project's benchmark and was not edited.
- `jobs/scripts/start_worker.sh` still listens on a queue that nothing routes to.
- Local development without `SELF_HOSTED_PLAN` now gets the `researcher` limits.
