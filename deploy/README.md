# Personal Cloud Run deploy

One user, scale to zero, cold starts accepted. Target cost: a few dollars a
month, most of it Gemini usage. Decisions and acceptance checks:
[`docs/work/INTENT-personal-cloud-run-deploy.md`](../docs/work/INTENT-personal-cloud-run-deploy.md).

```
                 ┌────────────── Cloud Run service "openpaper" (one origin) ─────────────┐
 browser ──────► │ caddy :8080 ─► /api/*, /docs, /admin ─► server (FastAPI, gunicorn x1)   │
                 │               └► everything else      ─► client (Next.js)              │
                 └───────────────────────────────────────────────┬──────────────────────┘
                                                                 │ Cloud Tasks (OIDC)
                 Neon Postgres (Singapore)  ◄── server            ▼
                 GCS bucket (PDFs, backups)   ◄── server, jobs    Cloud Run "openpaper-jobs"
                 Cloud Scheduler: nightly backup job, daily Zotero sync       (PDF parsing, 30 min max)
```

What changed in the fork to make this work, all switched by environment and
off by default so upstream merges stay clean:

| Switch | Effect |
|---|---|
| `TASK_BACKEND=cloudtasks` | server enqueues on Cloud Tasks instead of the Celery broker; jobs runs tasks in-process at `POST /tasks/run`. RabbitMQ and Redis disappear. |
| `ALLOWED_EMAILS=a@x,b@y` | sign-in limited to those addresses (Google and email code). |
| `SELF_HOSTED_PLAN=researcher` | every user gets that plan's limits; this is also the default when it is unset or not a plan. `basic` caps you at 10 papers and 2 projects. There is no payment and no subscription. |
| missing `FIRECRAWL_API_KEY` | server starts; the web-scrape tool fails only when called. |
| missing `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` | provider skipped instead of failing startup; set `LLM_FALLBACK_PROVIDER=` empty. |
| missing `E2B_API_KEY` | server starts; chart unit conversion and computed columns report the missing sandbox. |
| missing `RESEND_API_KEY` or `MAIL_FROM_ADDRESS` | no email is sent; the functions log and return. The sender and `MAIL_REPLY_TO` have no default. |
| missing `ROOT_EMAIL` / `CROSSREF_MAILTO` | no alert goes to an administrator; Crossref requests carry no contact and use its slower public pool. |
| `WEB_CONCURRENCY=1` | gunicorn worker count (Cloud Run reports the host's CPUs). |
| `--build-arg NEXT_PUBLIC_API_URL=...` | client image for a different origin, no PostHog key. |
| `AWS_ENDPOINT_URL_S3` | boto3 talks to GCS through its S3 interop API with an HMAC key (no code change; botocore honours it). |

## Secrets

No secret is ever written to a local file. `deploy/config.env` (committed)
holds only non-secret settings. Secret values are typed once at a prompt, or
piped on stdin, and go straight into Secret Manager:

```bash
deploy/deploy.sh secrets-init                 # prompts for every secret not yet set
deploy/deploy.sh secret-set GOOGLE_CLIENT_SECRET   # rotate one
powershell.exe -c Get-Clipboard | tr -d '\r\n' | deploy/deploy.sh secret-set DATABASE_URL   # or pipe it (WSL clipboard)
deploy/deploy.sh secrets-status
```

Cloud Run resolves them at deploy time (`secretKeyRef`, always `latest`), the
migrate and backup jobs the same way, and the Zotero scheduler job reads
`JOBS_INTERNAL_SECRET` from Secret Manager when it is (re)created. The runtime
service account has `secretmanager.secretAccessor`; your user account only
needs it to add versions. Rotating a secret is `secret-set` then `deploy`.

| Secret | Source |
|---|---|
| `DATABASE_URL` | Neon pooled connection string |
| `DATABASE_URL_DIRECT` | Neon direct string (backups); blank copies `DATABASE_URL` |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | OAuth web client in the personal project |
| `GCS_HMAC_ACCESS_ID`, `GCS_HMAC_SECRET` | created by `bootstrap` for the runtime SA, never shown |
| `JOBS_INTERNAL_SECRET`, `ADMIN_SECRET_KEY` | generated at the prompt when left blank |
| `EXA_API_KEY` | optional Exa API key; add with `deploy/deploy.sh secret-set EXA_API_KEY` |

## One-time operator steps

By default the public URL is deterministic (`https://openpaper-<project-number>.<region>.run.app`). An optional Cloudflare Worker hostname is configured below.

1. **gcloud, personal account.** Keep the work configuration untouched:
   ```bash
   gcloud config configurations create personal
   gcloud auth login          # jansammat26@gmail.com
   ```
2. **Check `deploy/config.env`** (project id, region, allowed emails), then:
   ```bash
   deploy/deploy.sh bootstrap   # project, billing (prompts), APIs, registry, SA, queue
   deploy/deploy.sh oauth-uri   # the redirect URI for step 3
   ```
3. **Google OAuth** in the new project: APIs & Services → OAuth consent screen
   (External, Testing, add your Gmail as a test user) → Credentials → OAuth
   client (Web application) with the redirect URI from step 2.
4. **Storage** needs nothing from you: bootstrap created the private GCS
   bucket, its CORS rule for the service origin, and the HMAC key.
5. **Neon.** New project, region `aws-ap-southeast-1` (Singapore). Keep the
   pooled and direct connection strings at hand for the prompt.
6. **Gemini** needs nothing from you: it runs on Vertex AI as the runtime
   service account (bootstrap enables the API and grants `aiplatform.user`),
   billed to the project, so Google AI Pro Cloud credits can cover it.
7. **Enter secrets, then ship:**
   ```bash
   deploy/deploy.sh secrets-init
   deploy/deploy.sh build && deploy/deploy.sh migrate && deploy/deploy.sh deploy && deploy/deploy.sh schedule
   ```
8. Open the URL, sign in with the allow-listed Gmail, upload a PDF.

## Day to day

```bash
deploy/deploy.sh build && deploy/deploy.sh migrate && deploy/deploy.sh deploy   # ship a change
deploy/deploy.sh build server    # one image, for a staged release of the server alone
deploy/deploy.sh build cloud     # Cloud Build instead of this machine
deploy/deploy.sh logs            # web service logs
deploy/deploy.sh logs openpaper-jobs
deploy/deploy.sh backup-now      # ad-hoc dump to the bucket (backups/ prefix)
```

`build` runs on this machine and needs Docker to be running. Docker keeps finished
layers, so an unchanged image costs seconds and the push sends only new layers.
`deploy` looks up all of client, server, jobs and caddy at the current `TAG`, so
build all of them before it; a staged release can name one image by digest.

Rollback: Cloud Run keeps revisions; `gcloud run services update-traffic openpaper --to-revisions=<rev>=100 --region asia-southeast1`.

A release is staged first and promoted after a check, as the records in `docs/work` show: `gcloud run services update openpaper --no-traffic --tag=<name> --container=client --image=<client@digest> --container=server --image=<server@digest>`, a smoke check on the tag address, then `update-traffic`. `deploy.sh deploy` replaces the whole service and moves traffic at once.

## Behaviour to expect

- **Cold start** 10 to 20 s on the first request after idle; the three
  containers start together. Neon resumes in about a second; `pool_pre_ping`
  handles the stale connection.
- **Upload progress** shows "pending" until the PDF finishes, because Cloud
  Tasks has no readable task state. Completion and failure arrive by webhook.
- **Request size** on Cloud Run is 32 MiB per request; PDFs above that will
  not upload. Rare for papers.
- **Retries.** The queue retries failures for at least 24 hours with exponential
  backoff (10 seconds to 10 minutes, 100 attempts). Persisted results under
  `job-outcomes/` are retained for at least the retry horizon; configure a
  bucket lifecycle rule to delete them after 7 days. A crash before the result
  is persisted can repeat inference. Recovery after the retry horizon is not guaranteed.
- **Backups** land in `backups/` in the bucket nightly at 02:30 Manila
  time, kept 14 days. Restore with `pg_restore --no-owner -d "$DATABASE_URL_DIRECT" file.dump`.

## Costs (expected)

| Item | Monthly |
|---|---|
| Cloud Run (web + jobs, a few hours of use) | within free tier, else under $3 |
| Builds | $0 on this machine; `build cloud` uses the Cloud Build free tier |
| Cloud Tasks, Scheduler, Secret Manager | cents |
| Neon free tier (0.5 GB) | $0 |
| GCS (a few GB in asia-southeast1, plus egress when reading) | about $0.10 plus cents |
| Gemini Flash on Vertex AI | usage; a few dollars at heavy reading |

## Troubleshooting

- `services replace` complains about a missing secret: `deploy.sh secrets-init`
  creates every referenced secret (placeholder `unset` when left blank); rerun it.
- `builds submit` permission errors: new projects build as the compute default
  service account; bootstrap grants it `roles/cloudbuild.builds.builder`.
  Re-run bootstrap if the project predates that.
- PDF viewer says `NetworkError`: the bucket CORS origin must match the
  service URL exactly; rerun `bootstrap` (it rewrites the rule).
- PDF viewer 403 on the file: the app presigns by object key with the HMAC
  key, so the bucket stays private. Check `secrets-status` shows both
  `GCS_HMAC_*` set and that the runtime SA has `storage.objectAdmin`.
- Internal calls return 403: the shared secret travels in the `X-Jobs-Secret`
  header, never in `Authorization`. Cloud Tasks overwrites `Authorization` with
  its OIDC token and Cloud Scheduler does not deliver a user-set bearer; the
  server and the jobs runner accept either header, the Cloud Run path uses the
  custom one.
- Cancelling an upload returns `CANCEL_ERROR`: the runtime SA needs
  `roles/cloudtasks.taskDeleter` (bootstrap grants it).

## Local development is unchanged

With `TASK_BACKEND` unset everything runs as in `DEVELOPMENT.md`
(Celery, RabbitMQ, Redis, `scripts/dev`).

## The public address: a Cloudflare Worker

The one public address is `https://zetesis.sammatuba.com`, the only custom
domain of the Worker `zetesis` in `deploy/cloudflare`. The Worker has no
`workers.dev` address. The Worker uses a fixed Cloud Run upstream,
streams requests and responses, follows no redirects, and marks responses
`no-store`. A request for any other hostname of the Worker is answered with a
308 to the canonical one (`CANONICAL_HOST` in `wrangler.jsonc`), path and query
kept. It does not make the Cloud Run service private.

The address is fixed in four places, and all four must agree:

1. `deploy/cloudflare/wrangler.jsonc`: the custom domain and `CANONICAL_HOST`.
   From `deploy/cloudflare`: `npx wrangler login`, `npx wrangler deploy --dry-run`,
   then `npx wrangler deploy`.
2. `PUBLIC_ORIGIN` in `deploy/config.env`. The client build embeds it, and the
   server takes its allowed origin, its cookie origin and its OAuth callback
   from it. Changing it means `deploy/deploy.sh build` and a new revision.
3. The Google OAuth web client: the redirect addresses
   `<origin>/api/auth/google/callback` and `<origin>/api/mcp/auth/callback`.
4. The CORS rule of the PDF bucket, which lists the exact origin.

To move the address: add the new one in places 1, 3 and 4 beside the old one,
build and stage with the new `PUBLIC_ORIGIN`, then move traffic and set
`CANONICAL_HOST` together. Sign-in cookies, unsaved drafts in the browser and
connected assistants belong to the old address and do not follow. Remove the
old address from places 3 and 4 only after the new one is verified.
Research folders bound with `scripts/research/workspace.py` keep the old address
until its `move` command changes each one.

Verify on the actual hostname: sign-in and sign-out, PDF upload and rendering,
and a streaming chat.

## Optional authenticated MCP

MCP is disabled by default. Register the exact Google OAuth redirect URI
`https://zetesis.sammatuba.com/api/mcp/auth/callback` in the existing
web OAuth client. The MCP endpoint is
`https://zetesis.sammatuba.com/api/mcp`; discovery is at
`/.well-known/oauth-protected-resource/api/mcp` and
`/.well-known/oauth-authorization-server`. Cloudflare and Caddy must forward
those routes plus `/authorize`, `/token`, `/register`, `/consent`, and the
callback to the server. The FastMCP Google provider handles OAuth and PKCE.

After review, run `deploy/deploy.sh mcp-secrets-init` to generate separate
signing and Fernet encryption keys directly in Secret Manager. It leaves
existing keys untouched. These keys and the database must persist across
revisions; replacing either invalidates existing sessions, and replacing the
encryption key makes stored OAuth records unreadable. Run the normal build and
`deploy/deploy.sh migrate`, set `MCP_ENABLED=true` in `deploy/config.env`,
then deploy. `MCP_ENABLED=false` disables MCP while retaining stored data.

MCP authorizes a verified Google email against the allowlist and an existing
active, unblocked user. Tools return only that user's papers and annotations,
and projects in which the user is a member. Search covers titles and abstracts;
the bounded paper text tool exposes extracted text and its page-offset map.
Appending a note requires a UUID request ID that must be reused for retries;
its ledger is kept until the paper or user is deleted. Notes are plain text.
The note API sends an ETag on GET; conditional PUT requires that value in
`If-Match` (as received: the proxy's `-gzip` or `-zstd` suffix and a weak
marker are accepted), returns 412 if stale, and requires a precondition (428) when MCP
is enabled. POST returns 409 if a note already exists. The browser should keep
the unsaved draft on conflict and reload before trying again.

The import of a saved investigation uses one more path,
`PUT /api/mcp/investigation-import`, which Caddy already sends to the server with
the rest of `/api/*`. It takes no OAuth token: its credential is the
`X-Import-Ticket` header, which every proxy must pass on and no log should record.
A tool issues that ticket under OAuth and it is valid for 15 minutes. Its key is
derived from `MCP_STORAGE_ENCRYPTION_KEY`, so replacing that secret voids open
tickets. The route accepts at most 2,000,000 bytes. The body limits of Cloudflare
and Cloud Run have not been checked against it.

Local protocol tests use a fake verifier, and the isolated PostgreSQL tests
exercise encrypted storage and concurrent note transactions. A real Google
OAuth flow, ChatGPT/Work registration, client connection, and long-lived refresh
remain live acceptance checks.
