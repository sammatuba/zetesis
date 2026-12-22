# Zetesis MCP project management

The authenticated MCP server exposes five project operations. These tools reuse the existing SQLAlchemy project membership model and subscription checks. Release evidence belongs in `docs/work/VERIFICATION-mcp-project-release.md`.

| Tool | Permission | Behavior |
| --- | --- | --- |
| `create_project(title, request_id, description?)` | Authenticated user, within plan's project quota | Atomic project and creator admin role creation; UUID `request_id` ensures a retry does not duplicate the project |
| `update_project(project_id, title?, description?, clear_description?)` | Project admin | Updates only explicitly supplied fields |
| `list_project_papers(project_id, offset?, limit?)` | Project member | Paginated project paper metadata; no signed PDF links |
| `add_paper_to_project(project_id, paper_id)` | Project admin/editor and paper owner | Checks quota and association before adding |
| `remove_paper_from_project(project_id, paper_id)` | Project admin/editor | Unlinks association only; underlying library paper and notes remain |

## Import of a saved investigation

`prepare_investigation_import(project_id, sha256)` imports a bundle file that the browser exported (`openpaper/investigation-bundle`, version 1). It needs an editor role and a project whose investigation is empty.

1. The assistant computes the SHA-256 of the file on the computer that holds it, and calls the tool. The tool saves nothing. It returns a `curl` command for a POSIX shell, with a ticket that is valid for 15 minutes.
2. The assistant puts the full path of the file into the command and runs it as one shell call. If the path has a single quote, the assistant does not run the command and asks the user to rename the file; otherwise a part of the file name could run as a command. `curl` sends the raw bytes to `PUT /api/mcp/investigation-import`.
3. The server checks the ticket, then the size and the hash of the bytes, then the account and the project role. Then it saves once.

The text never passes through a tool argument, so the model does not copy it. A changed byte or a wrong hash is refused.

What the import changes on purpose: all ids are new; each paragraph keeps its old id and gets a label with the hash of the file; every source arrives unbound; an unbound source keeps its note; the text of source quotations is emptied; the marks for AI-written and for already reviewed paragraphs are replaced by the mark "imported, not reviewed"; canvas positions of papers in the file are dropped, and a canvas layout saved in the project is replaced. The answer of the upload lists this and gives the counts. The counts include archived claims and findings, which `get_project_investigation` leaves out.

**Success and retries.** Only `imported` and `already_imported` mean success. After any other answer, or no answer, run the same command again: it cannot write twice. The status `unknown`, or an error without the JSON answer, means that the outcome is not known until that second run. The server recognises a repeated file by the label on its paragraphs. A bundle without paragraphs has no label, so a repeat of it is refused as saved work.

**Refusals.** A project with any saved work is refused; there is no option to replace it. A canvas layout alone does not count as work: the tool then gives a ticket with a warning, and the import replaces the layout. A text with a NUL character is refused, because PostgreSQL cannot store it. The answer to an invalid file names the first bad field, but never a value or a field name that only the file contains. If someone saves between the ticket and the upload, the upload answers 409 and their work stays. A project on converted research storage is refused.

**What the server cannot check.** It cannot know who wrote a file. The controls are the empty-project rule, the mark on the paragraphs, and the user's approval of the tool call and of the command. Do not put this tool on an automatic allow list. There is no undo.

## Auth boundary

Each tool obtains the actor exclusively through `current_user(db)` in `server/app/mcp/server.py`. This verifies the Google OAuth token and maps its email to an active, unblocked database account. No tool accepts a user ID, email, or role argument from the caller. The project and paper operations then check membership and ownership against database state.

One route is an exception: `PUT /api/mcp/investigation-import` takes no OAuth token, because a shell should not hold one. Its only credential is the ticket in the `X-Import-Ticket` header, which `prepare_investigation_import` issued under OAuth. The ticket is encrypted and holds the verified email, the project, the hash of the file and the revision of the investigation. It reads nothing and writes one file once. The route checks the ticket before it reads the body or opens the database, and then checks the account, the allowlist and the project role again. It ignores the session cookie and any bearer token.

Do not treat model-authored roles or paper IDs as authority. UUIDs identify resources; they do not authorize them.

## Retry semantics

Generate a random UUID for each *new* project creation request and keep it unchanged across retries. The server derives a stable project ID from the authenticated user ID and request ID and records the original payload hash in `mcp_project_requests`, atomically with the project and creator membership. Titles are trimmed; omitted and null descriptions are equivalent. A repeated call with the same original payload returns `already_created` with the project's current metadata, even after a rename or description edit. A changed original payload fails. After project deletion the request history remains and the server rejects reuse without recreating the project. This does not deduplicate independent requests with different UUIDs.

MCP creation, browser creation, and invitation acceptance serialize quota admission on the user's row until their transaction commits. Replay lookup precedes quota checking; a retry of a successful request consumes no additional capacity.

Paper additions through MCP, browser batches and PDF-upload associations lock the project before checking duplicates and capacity. Browser batches commit together and count only distinct, new associations. A database constraint enforces one association per project/paper pair. The release migration retains one row for any legacy duplicate link; underlying research content is untouched.

Add and remove operations are state-idempotent (`already_present`, `not_present`). Update operations are idempotent when the same values are supplied.

Removing a project-paper association is annotated `destructiveHint=True`: it changes shared project contents. The explicitly authorized project-management scope permits this bounded unlink; it preserves the underlying paper, notes, highlights and annotations. MCP project deletion and role administration remain excluded.

`update_project` is also annotated `destructiveHint=True` because overwriting fields or clearing a description can remove prior content.

## Validation

- Project title: 1–200 characters after trimming.
- Project description: at most 10,000 characters.
- Project IDs, paper IDs and creation request IDs: valid UUID strings.
- Paper list: `offset >= 0`, `1 <= limit <= 100`.
- Members can list; only admins may update; admins/editors may add or remove; a member cannot link someone else's paper by its UUID.
- The quota gate is evaluated only for new projects or new project-paper associations.

## Test and rollout

Run from `server/`:

```bash
uv run python -m unittest tests.test_mcp_project_tools
uv run python -m unittest discover -s tests
uv run python ../scripts/ci/run_isolated_postgres.py
```

Before deploying, run the app in its disposable development stack, exercise the five tools with authenticated owner, editor, viewer, and non-member accounts, and confirm a second `create_project` invocation using the *same* request UUID produces no duplicate.

The required PostgreSQL runner creates a socket-only cluster and rejects skipped tests; `--run-existing` uses only an existing guarded disposable cluster without stopping or deleting it. Its transport tests use actual mappings and quota checks and substitute Google token verification only. Actual OAuth is verified separately against the live installation with an existing authorized connection.

Build the reviewed backend, apply the additive ledger migration with `bash deploy/deploy.sh migrate`, then deploy. Application rollback leaves the ledger migration and its records intact. Do not downgrade production schema to roll back code.

After merge and deployment, reconnect/refresh the Zetesis MCP integration if the ChatGPT tool manifest still lists only the older tools. Availability in source code does not imply availability on the deployed MCP endpoint.

## Deferred

Bulk management, shared-paper fork workflows, project deletion, account impersonation, and role administration are excluded from this extension. Adding those would require separate risk review.
