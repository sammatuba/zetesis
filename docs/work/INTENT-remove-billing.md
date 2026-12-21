# Remove the original project's billing, referral and onboarding-survey code

Owner request, 2026-12-21: "clean up fully as well". Asked what that covers, the owner chose, among others, "Billing and referral code": the original project's subscription, payment, referral and onboarding-survey code, with its Upgrade links.

This follows [INTENT-cut-upstream-ties.md](INTENT-cut-upstream-ties.md), which left that code in place and redirected `/pricing`.

## Outcome

Zetesis is a private instance with no payment. Nothing in the application offers a plan, an upgrade, a checkout, a referral or a survey about how the user found the product, and no code path calls Stripe. The usage limits stay, as fixed limits of the instance.

## Decisions

- **Limits stay.** `SUBSCRIPTION_LIMITS` and the checks built on them remain. The plan is the one named by `SELF_HOSTED_PLAN`, and `researcher` when it is unset or not a plan. No subscription row is looked up to decide it. Production sets `SELF_HOSTED_PLAN=researcher` today, so its limits do not change.
- **The usage endpoints stay, with the same shape.** `GET /api/subscription/user-subscription` and `GET /api/subscription/usage` keep their paths and fields, because the client's limit checks read them. Fields that described a Stripe subscription take the constant value of "no subscription".
- **No schema change.** The tables and models for subscriptions, referrals and onboarding stay, and no migration is written. The revision before this one must still run against the same database on a rollback.
- **A limit that is reached says so and stops.** The message names the limit. It offers no upgrade and no link.

## In scope

Server:

- Remove the routes and code for checkout, the customer portal, the interval change, resubscribe and the Stripe webhook.
- Remove the referral routes, service, settlement callback and their emails. `webhook_api.py` is shared with the PDF and data-table webhooks: remove only the referral part.
- Remove the onboarding-survey endpoint.
- Remove the billing and referral functions from `app/helpers/email.py` and the `subscription_welcome.html` template; update `tests/test_email_sender.py`, which calls one of them.
- Remove the Stripe calls from every remaining module (`admin.py`, `abuse_detection.py`, any other). Remove the `stripe` dependency if nothing imports it afterwards, and refresh `uv.lock`.

Jobs:

- Remove the task `delayed_referral_settlement_callback` and its registration.

Client:

- Remove the page `/subscribed`, the referral dialog, toast, hook and menu entry, the referral code field on the sign-in page, the onboarding survey, and every "Upgrade", "View plans" and "Plans" link or button.
- Limit messages keep the number and lose the offer.
- Remove the Stripe packages and `NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY` from the client, its Dockerfile and `deploy/cloudbuild.yaml`.
- Keep the redirects for `/pricing` and add one for `/subscribed`, to `/`.

Docs: the rows of `deploy/README.md`, `DEVELOPMENT.md` and the `.env.example` files that describe Stripe.

## Out of scope

- The database schema and existing rows.
- The limits themselves and where they are enforced.
- Any change to the research pages.
- The release. A release follows as its own step.

## Failure cases

- A client built before this change calls a removed endpoint: it gets a 404 and nothing else breaks.
- `SELF_HOSTED_PLAN` holds a value that is not a plan: `researcher`, with a warning in the log.
- A user who had a subscription row: the row is ignored, not deleted.

## Checks

1. Server: `GEMINI_API_KEY=test uv run python -m unittest discover -s tests` passes, and `uv run python ../scripts/ci/run_isolated_postgres.py` passes with no skip.
2. The server starts: `GEMINI_API_KEY=test uv run python -c "import app.main"` imports with no Stripe key set.
3. Client: `npx tsc --noEmit` (errors under `.next/` from an old build do not count; delete `.next` first), `npx next lint`, `npm run -s test:textfold`, `npx next build`.
4. `git grep -i -E "stripe|referral|/pricing|/subscribed|Upgrade"` over `client/src`, `server/app`, `jobs/src` and `deploy`: what remains is the models and their tables, the migrations, the two redirects, and words that only happen to match (each one listed in the report).
5. A test that the limits follow `SELF_HOSTED_PLAN` and default to `researcher`, and a test that the two usage endpoints answer with the same fields as before.
