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

- A sign-in. Nobody has signed in on the new address, and no page behind sign-in was opened on any Zetesis revision.
- A PDF opened from the bucket at the new address.
- A connected assistant at `https://zetesis.sammatuba.com/api/mcp`.

## Rollback

Two steps, in this order:

1. In `deploy/cloudflare/wrangler.jsonc` remove the `CANONICAL_HOST` line, then `npx wrangler deploy`.
2. `gcloud run services update-traffic openpaper --region asia-southeast1 --to-revisions=openpaper-00058-jac=100` (Zetesis at the old address, with the billing code), or `openpaper-00054-sos` (before the rename, the last revision the owner checked signed in).

The jobs service can stay on its new revision: the task it lost was only ever queued by a payment event.

## What the move costs

- A sign-in at the new address. The session cookie belonged to the old one.
- Drafts that a browser kept for the old address stay with it. They can be reached again only by turning the redirect off.
- A connected assistant must be added again at `https://zetesis.sammatuba.com/api/mcp`. Its tokens were issued for the old address.
- The folder bindings in `ai-safety` store the old address, and `workspace.py` refuses an online check against a different one. It has no command to move a binding. Not built.

## Left for later

- The two old redirect addresses in the Google OAuth client, the two old origins in the bucket rule, and the two `papers` hostnames. They stay until the owner has signed in on the new address and says whether the old hostnames go.
