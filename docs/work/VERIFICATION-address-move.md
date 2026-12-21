# Verification: the public address moved to zetesis.sammatuba.com

Owner request, 2026-12-21: "update the cloudflare papers.sammatuba.workers.dev and papers.sammatuba.com accordingly. clean up fully as well". Asked which address Zetesis should live at, the owner chose `zetesis.sammatuba.com`, with the two `papers` addresses redirecting to it. How the address is fixed, and how to move it again, is in `deploy/README.md`, section "The public address: a Cloudflare Worker".

## What was found first

- `papers.sammatuba.com` was a custom domain of the Worker `papers`, added in the Cloudflare dashboard. No file or record named it. The application did not accept it as its address: the client, the allowed origin, the OAuth callbacks and the bucket rule all named `papers.sammatuba.workers.dev`.
- The Worker's settings file listed no custom domain, so a deploy from it could have dropped that hostname.

## Steps, in the order taken

1. Bucket CORS rule: `https://zetesis.sammatuba.com` added beside the two origins already listed.
2. Worker: a tested rule that sends every hostname other than `CANONICAL_HOST` to it with a 308, path and query kept. Three tests pass.
3. Worker deployed with three hostnames and no canonical host: `zetesis.sammatuba.com` and `papers.sammatuba.com` as custom domains, and `papers.sammatuba.workers.dev`.
4. `PUBLIC_ORIGIN=https://zetesis.sammatuba.com`; build `da45c67e-8e2e-4932-8487-b1746688839e`, tag `master-98a6e7c8`, which also carries the removal of the billing code ([VERIFICATION-remove-billing.md](VERIFICATION-remove-billing.md)).
5. Staged without traffic as `openpaper-00061-van`, with `CLIENT_DOMAIN`, `API_DOMAIN` and `GOOGLE_REDIRECT_URI` set to the new address on the server container. On the staged address: health 200, the title, and both `/.well-known` documents naming the new host. An earlier candidate, `openpaper-00060-nax`, carried the address change only and was never given traffic.
6. The owner added the two redirect addresses to the Google OAuth client. A probe of Google with each address answered "refused" three times during the day and "accepted" before the cutover.
7. Cutover: the jobs service to `openpaper-jobs-00013-6f8` (image `master-98a6e7c8`, the referral task removed), traffic to `openpaper-00061-van`, then the Worker with `CANONICAL_HOST` (version `663399a8-e478-4674-a2e5-e299f05d3ea8`).

## Checks after the cutover

On `https://zetesis.sammatuba.com`:

- The smoke check passes: health, sign-in page with the title and no analytics tag, the redirects of the removed pages, the connector metadata, and 401 for a call to `/api/mcp` without a token.
- The start of Google sign-in names `https://zetesis.sammatuba.com/api/auth/google/callback`.
- A request with `Origin: https://zetesis.sammatuba.com` is answered with that origin allowed.
- `/api/referral/me` and `/api/onboarding` answer 404; `/api/subscription/usage` answers 401 without a session.

Old addresses: `papers.sammatuba.workers.dev/projects/abc?tab=read`, `papers.sammatuba.com/login` and `papers.sammatuba.workers.dev/api/mcp` each answer 308 to the same path on the new host.

## Not checked

- A sign-in, at the time of the cutover. Later the service log of `openpaper-00061-van` showed one (see below). That is read from the log; the owner did not report it. The revision live at the end, `openpaper-00064-kim`, had no signed-in use when this record was closed.
- A PDF upload through the jobs service. Its revision `openpaper-jobs-00013-6f8` started and logged no error, and has run no task. Fallback: `gcloud run services update-traffic openpaper-jobs --region asia-southeast1 --to-revisions=openpaper-jobs-00012-ztl=100`.
- A PDF opened from the bucket at the new address.
- A connected assistant at `https://zetesis.sammatuba.com/api/mcp`.

## Rollback

Two steps, in this order:

1. In `deploy/cloudflare/wrangler.jsonc` remove the `CANONICAL_HOST` line, then `npx wrangler deploy`.
2. `gcloud run services update-traffic openpaper --region asia-southeast1 --to-revisions=openpaper-00058-jac=100` (Zetesis at the old address, with the billing code), or `openpaper-00054-sos` (before the rename, the last revision the owner checked signed in).

The jobs service can stay on its new revision: the task it lost was only ever queued by a payment event.

## What the move costs

- A sign-in at the new address. The session cookie belonged to the old one.
- Drafts that a browser kept for the old address stay with it. While the redirect existed they could be reached by turning it off. Since the old hostnames were removed they cannot be reached.
- A connected assistant must be added again at `https://zetesis.sammatuba.com/api/mcp`. Its tokens were issued for the old address.
- The folder bindings in `ai-safety` store the old address, and `workspace.py` refuses an online check against a different one. It has no command to move a binding. Not built.

## After the owner signed in: the old addresses removed

The owner approved the full cleanup on 2026-12-21 ("yes ok with full cleanup"), with the old hostnames to go once a sign-in at the new address had happened. The service log of `openpaper-00061-van` then showed a Google sign-in callback answered 302 and project pages answered 200, with no response of 500 or above.

1. A second release, for the second review of the billing removal: build `b8aeeadf-6a6e-49d2-8fb3-5cb07a6adb5f`, tag `master-6c763a51`, staged without traffic as `openpaper-00064-kim`, checked, then moved to 100%. The smoke check passes on the live address.
2. Worker: deployed under the name `zetesis` with the one custom domain `zetesis.sammatuba.com` and no `workers.dev` address (version `034efaf3-4d81-4cd1-bd71-ef82f6b47ea3`). The hostname moved from the Worker `papers` with no failed request in six checks three seconds apart. The Worker `papers` was then deleted, which removed `papers.sammatuba.workers.dev` and `papers.sammatuba.com`.
3. Bucket rule: only `https://zetesis.sammatuba.com`. Checked from outside: the bucket allows the new origin and no longer allows the old one.
4. Cloud Run: the three test addresses and 14 revisions deleted. Kept: `openpaper-00064-kim` (live) and `openpaper-00061-van`; `openpaper-jobs-00013-6f8` (live) and `openpaper-jobs-00012-ztl`.
5. Artifact Registry: 49 images deleted in two passes, each time after a check that no kept revision or job uses them. Nine remain: those of the four kept revisions, and the two that the backup and migration jobs run (`backup:master-9fb3c91c`, `server:master-c3d53fdc`). Both job images still resolve.
6. The 61 source archives of past builds in the Cloud Build bucket deleted (332 MiB).
7. `npx wrangler logout`. No Cloudflare credential is left on this machine.

## Rollback from here

- To the release before the second review fixes: `gcloud run services update-traffic openpaper --region asia-southeast1 --to-revisions=openpaper-00061-van=100`.
- The address cannot be rolled back by a command any more. The old hostnames and the revisions built for them are gone. To bring one back, follow "To move the address" in `deploy/README.md`.
- The "Rollback" section above describes the state before this cleanup and no longer applies.

## Checked at the end

- A new folder can be bound at the new address in a root that holds a binding at the old one (tried in a temporary folder with `workspace.py bind`). Moving an existing binding to the new address is refused, as before.
- `papers.jansammat26.workers.dev`, an origin that the bucket rule listed and no record explained, does not resolve. It was dropped from the rule with the other old origin.
- `docs/work/corpus-manifest.json` holds no address of the old origin. The service file sets no Zotero keys.
- More was deleted than the list shown to the owner named: `openpaper-00060-nax` and its two images, which that list kept as a fallback with the billing code, went in the second pass after the sign-in was seen; and all 61 build source archives were removed, not only those of the day.
- The description and website of the GitHub repository still read "Open Paper" and `https://openpaper.ai`. Not changed; it is a setting of the repository and is asked of the owner.

## Left for the owner

- Remove the two old redirect addresses (`https://papers.sammatuba.workers.dev/...`) from the Google OAuth client. They are harmless and unused.
- Old links to `papers.sammatuba.workers.dev` no longer answer. The project links and bindings in `ai-safety` name that address; changing them belongs to a session there. `workspace.py` has no command to move a binding to a new address.
- Add the connector again at `https://zetesis.sammatuba.com/api/mcp`.
