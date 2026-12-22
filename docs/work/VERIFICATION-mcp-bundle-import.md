# Verification: import a saved investigation through the MCP connector

Intent: `INTENT-mcp-bundle-import.md`. Date: 2026-12-23. Not released.

All test bundles are synthetic. Every database run used the disposable, socket-only cluster of `scripts/ci/run_isolated_postgres.py`. Google token verification is replaced in the tests.

## Runs

| Command | Result |
|---|---|
| `server/.venv/bin/python scripts/ci/run_isolated_postgres.py` | Ran 250 tests, OK, no test skipped |
| In `server/`, with the dummy environment of that runner: `.venv/bin/python -m unittest tests.test_connection_check tests.test_mcp_routing tests.test_mcp_protocol tests.test_project_investigation tests.test_mcp_project_tools tests.test_mcp_research_import tests.test_mcp_upload_download tests.test_cors_etag` | Ran 42 tests, OK |

`tests/test_connection_check.py` is unchanged.

## What the tests show

| Check | Test |
|---|---|
| Texts, notes of unbound sources and order are kept; ids are new and references follow | `test_portable_document_keeps_every_text`, `test_bundle_import_over_mcp` (reads the stored row) |
| Every paragraph is marked imported and not reviewed, and needs review | `test_portable_document_marks_imports`, `test_bundle_import_over_mcp` |
| Without a valid ticket: 401, no byte of the body read, no database session. A ticket sent as a bearer token, an OAuth token alone and a session cookie alone are refused | `test_investigation_upload_gate`, `test_ticket` |
| A changed byte and stripped line breaks give 422; one byte over the limit gives 413 | `test_investigation_upload_gate` |
| An invalid bundle is refused before the save. The answer repeats no value and no field name that only the file contains. A text with a NUL character is refused | `test_bundle_refusals`, `test_import_that_grows_over_the_limit` |
| A byte order mark, and the written-out escape of a NUL, are accepted | `test_harmless_oddities_are_accepted` |
| A canvas layout alone gives a ticket with a warning, and the import replaces the layout. Saved work is refused; a save after the ticket gives 409 and stays; a used ticket does not work after the project is cleared | `test_bundle_import_never_replaces_work` |
| A repeat and two concurrent uploads write once, on a new project and on a saved blank one | `test_bundle_import_retry_and_race` |
| The upload route checks at most two files at once | `test_bundle_imports_take_turns` |
| A viewer, a non-member, and an account that is demoted, removed, blocked, inactive or off the allowlist after the ticket | `test_bundle_import_roles_and_revocation` |
| Converted storage; a failed commit leaves no row and the same ticket then works. A database error gives the status `unknown`, and neither the log nor the answer repeats the document | `test_bundle_import_converted_project`, `test_bundle_import_failed_commit` |

## The tests fail when the behaviour is removed

Before the review, each line of code was broken alone, one named test was run, and the file was restored byte for byte. All 25 changes made the test fail.

- **Ticket and upload:** body read before the ticket; no expiry; a non-ASCII header not caught; the storage key used as the ticket key; the hash not compared; no size limit; no `no-store`; the ticket also accepted as a bearer token.
- **Text and marks:** notes always replaced; paragraph text trimmed; an anchor kept; an earlier review kept; spaces changed on the way in; a wrong hash in the label.
- **Refusals:** deep nesting, a lone surrogate and growth over the limit not caught; a title ignored in the empty check; every project counted as empty; converted storage not refused by the tool; the write role not checked by the tool.
- **Saving once:** the account not checked at the upload; a repeat not recognised; the current revision used in place of the ticket's; the investigation read before the save.

After the review, 11 more changes were made the same way in a copy of the code. All 11 made the named test fail:

- **Text and marks:** only claim cards keep a canvas position.
- **Refusals:** an unknown field named; the keys of the two dictionaries named; every error listed; a NUL character not refused; a byte order mark refused.
- **Upload and tool:** a database error not caught; its text logged; no limit on imports at once; no rule for a single quote in the path; no warning about a canvas layout.

## After the review

A last check of the fixes found two more points. The tool now tells the assistant not to run the command when the path has a single quote, and to ask for a new file name. The receipt says that a source that was already unbound keeps its note. The runner of the first table ran again after these edits: 250 tests, OK, in 160 seconds.

## One-off checks, not in the repository
- **A real capstone bundle.** A bundle of 119,660 bytes went through the tool, `bash` and `curl` into the disposable cluster: 6 claims, 20 findings, 5 relations, 23 sections and 72 paragraphs. All 436 authored text fields were compared with the file and none differed. The notes of the 20 unbound sources were kept. The same command again answered `already_imported`.

- **The browser preview.** The earlier code and the shared function ran on the same synthetic bundle with the same new ids. The answers were equal except for the note of the source that was already unbound.
- **The command itself.** `bash` and `curl` ran the returned command against the main application on 127.0.0.1 and the disposable cluster:
  - A file with spaces, brackets and braces in its name was imported, and its texts were equal to the file. A repeat answered `already_imported`.
  - With the placeholder left in place, `curl` stopped with exit code 26.
  - A file of 3,000,000 bytes gave 413 with a valid ticket and 401 with a changed one, each with the JSON answer.
  - A text with a NUL character gave a plain 500 and nothing was saved. This was before the review; such a file now gets a 422 before the save. The command was not run again after the review.
- **Memory of refused files.** Ten invalid files of 1.75 MB (125,000 bad fields each) were checked at the same time in one process, without the route. This is the peak of the whole process, which starts at about 80 to 113 MB:

  | Bad fields | Before the review | Now, ten at once | Now, two at once |
  |---|---|---|---|
  | Unknown fields | 439 MB | 298 MB | 140 MB |
  | Keys of `positions` | 1186 MB | 955 MB | 304 MB |

  The route therefore checks only two files at once. The memory of the route itself was not measured again.

## Not tested

- The live site, a real Google sign-in, and Claude Code or another assistant that uses the tool.
- The body limits of Cloudflare and Cloud Run, whether Cloudflare filters the upload, and what `curl` shows through the proxies when the server refuses early.
- What the proxies and the platform write to their logs.

## Known limits

- Only paragraphs carry the mark "imported, not reviewed".
- The server cannot know who wrote a file, and there is no undo.
- The browser import also keeps the notes of unbound sources now. Say so in the release note. The 422 answer of the preview route names the first bad field, but the page does not show it.
- The unsaved recovery file has already lost the notes of unbound sources when the browser writes it. No import can bring them back.
- An import removes the mark for AI-written paragraphs and puts the imported mark in its place. The receipt says so.
- The limit of two at once covers only the upload route, not the browser preview.
- A database error in a save from the browser can still write a part of the document to the server log. That code is older and was not changed.
