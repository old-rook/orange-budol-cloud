# Orange Budol Cloud — Small-Story Implementation Roadmap

**Status:** Owner-approved implementation roadmap
**Version:** 0.4
**Date:** 2026-11-29
**Planning principle:** Small, independently testable stories; preserve three distinct MVP releases.

## How to use this roadmap

- Implement in dependency order; avoid parallel work on shared schema/business rules.
- Each story should be a small PR/commit with focused tests.
- Do not start stories whose blocking product decision or feasibility gate is unresolved. Deferred technical details may be resolved inside their owning stories.
- A story is done only when its acceptance criteria pass, tests are run, documentation/configuration is updated, and the change is reviewed.
- No paid-service selection or major architecture change without explicit owner approval. Dependency installation is permitted when required for an approved story.

## Definition of done (all stories)

1. Scope matches the story and approved PRD/spec.
2. Backend authorization and validation are enforced server-side.
3. Relevant unit/integration/UI tests pass.
4. No secrets or sensitive data are logged or committed.
5. Migrations are reversible where practical and tested against PostgreSQL.
6. Error and empty states are handled.
7. UI labels currencies and stale/unverified states clearly.
8. Audit events are emitted for audited actions.
9. Code is reviewed; no unrelated cleanup.
10. A focused commit is created with a descriptive message.

---

# MVP 1 — Core ordering

**Release outcome:** The group can securely sign in, manage one active order, enter card selections manually, see totals, and preserve the foundation for private history/spending.

### M1-01 — Repository and development baseline
**Scope:** Establish agreed frontend/backend/agent/docs layout only after stack approval; document local run/test commands and environment variable names (no real secrets).  
**Dependencies:** PRD/spec approval; repository inspection.  
**Acceptance criteria:**
- Frontend and backend start locally using documented commands.
- Environment example contains placeholders only.
- Lint/test commands are documented and runnable.
- No unapproved dependencies or provider choices.
**Tests:** Smoke tests for app startup; lint/type checks.  
**Commit:** `chore: establish application development baseline`

### M1-02 — Backend configuration and health endpoint
**Scope:** FastAPI settings, structured logging, health/readiness endpoint.  
**Dependencies:** M1-01.  
**Acceptance criteria:** Missing required config fails safely; health endpoint exposes no secrets; readiness distinguishes database connectivity.  
**Tests:** Settings validation; health unit/integration tests.  
**Commit:** `feat(api): add configuration and health checks`

### M1-03 — PostgreSQL connection and Alembic baseline
**Scope:** SQLAlchemy engine/session, Alembic setup, first migration infrastructure.  
**Dependencies:** M1-02; PostgreSQL environment decision.  
**Acceptance criteria:** Migration upgrade/downgrade works against PostgreSQL; no business tables beyond approved initial schema.  
**Tests:** Migration integration test.  
**Commit:** `chore(db): add postgres and alembic baseline`

### M1-04 — User, group, membership, allowlist schema
**Scope:** Create users, groups, group_memberships, email_allowlist tables and constraints.  
**Dependencies:** M1-03; allowlist/role bootstrap decisions.  
**Acceptance criteria:** Unique identity/email rules and group membership constraints are enforced; roles cannot be assigned by member-facing API.  
**Tests:** Model/constraint tests.  
**Commit:** `feat(db): add identity and group membership schema`

### M1-05 — Google OAuth sign-in
**Scope:** Google OAuth flow and backend session creation.  
**Dependencies:** M1-04; Google OAuth project, callback URLs, session strategy approved.  
**Acceptance criteria:** Valid Google identity signs in; invalid state/nonce or invalid token rejected; logout invalidates session.  
**Tests:** Mocked OAuth success/failure and session tests.  
**Commit:** `feat(auth): implement google sign-in`

### M1-06 — Email allowlist gate
**Scope:** Enforce allowlist after Google authentication.  
**Dependencies:** M1-05.  
**Acceptance criteria:** Approved email gains only permitted group access; unapproved email receives no group data; email normalization follows approved policy.  
**Tests:** Approved/unapproved/case/alias cases.  
**Commit:** `feat(auth): enforce invitation allowlist`

### M1-07 — Trusted Super Admin bootstrap
**Scope:** Establish initial Super Admin from server-side configuration and prevent client-side role escalation.  
**Dependencies:** M1-04, M1-06.  
**Acceptance criteria:** Only configured identity receives Super Admin bootstrap; bootstrap value is not exposed/logged; ordinary requests cannot change roles.  
**Tests:** Bootstrap and escalation-negative tests.  
**Commit:** `feat(auth): bootstrap trusted super admin`

### M1-08 — Role authorization policies
**Scope:** Centralized permission checks for Super Admin, Admin, Member.  
**Dependencies:** M1-07.  
**Acceptance criteria:** Role matrix is encoded centrally; group scope is checked; denied actions return consistent errors.  
**Tests:** Parameterized role/action matrix.  
**Commit:** `feat(authz): add role and group policies`

### M1-09 — Group and membership read APIs
**Scope:** Current group, members list (safe fields), current user profile.  
**Dependencies:** M1-08.  
**Acceptance criteria:** Only active members can read group data; no lifetime spending fields leak.  
**Tests:** Authenticated/unauthenticated/cross-group tests.  
**Commit:** `feat(api): expose group membership reads`

### M1-10 — Order schema and one-active-order invariant
**Scope:** Orders table, statuses, database-level or transaction-safe one-active-order enforcement.  
**Dependencies:** M1-03, M1-08; definition of active statuses approved.  
**Acceptance criteria:** Concurrent creation cannot produce two active orders; group scoping is enforced.  
**Tests:** PostgreSQL concurrency/constraint tests.  
**Commit:** `feat(orders): enforce one active order per group`

### M1-11 — Order creation and retrieval
**Scope:** Admin opens an order; members read active order and summary.  
**Dependencies:** M1-10.  
**Acceptance criteria:** Only Admin/Super Admin creates; order number unique per group; no order returns a clear empty state.  
**Tests:** Role and group integration tests.  
**Commit:** `feat(orders): add order creation and read APIs`

### M1-12 — Order lifecycle transition service
**Scope:** Implement approved transition graph and status timestamps.  
**Dependencies:** M1-11; rollback/reopen policy and MVP1 Processing policy approved.  
**Acceptance criteria:** Only valid transitions accepted; every transition is attributable; Purchased is read-only.  
**Tests:** Full transition matrix and invalid transition tests.  
**Commit:** `feat(orders): implement lifecycle transitions`

### M1-13 — Card selection schema
**Scope:** Order items with owner, URL, printing/variant, language, condition, quantity, price and original snapshot, stock, retrieval time, verification state.  
**Dependencies:** M1-03, M1-10; manual-entry required/unknown fields decided.  
**Acceptance criteria:** Positive quantity; decimal-safe JPY; duplicate rows allowed; unverified status representable.  
**Tests:** Schema constraints and validation tests.  
**Commit:** `feat(cards): add order item model`

### M1-14 — Manual card URL entry API
**Scope:** Add a member's manually entered listing and details. No scraper.  
**Dependencies:** M1-13; URL validation policy.  
**Acceptance criteria:** Hareruya URL retained; manually supplied fields marked unverified; no arbitrary URL fetch/SSRF; only owner can add for self while Open.  
**Tests:** URL allowlist, invalid field, permission, status tests.  
**Commit:** `feat(cards): support manual listing entry`

### M1-15 — Member item edit and removal
**Scope:** Owner edits/removes own items while Open; admin manages all items in Open/Finalizing.  
**Dependencies:** M1-14; admin-finalizing behavior approved.  
**Acceptance criteria:** Unauthorized owner/admin edits rejected; status restrictions enforced; before/after audit foundation or temporary event hook is present as scoped.  
**Tests:** Ownership and order-status matrix.  
**Commit:** `feat(cards): add item update and removal`

### M1-16 — Pure financial calculation module
**Scope:** Card line totals, member subtotals, group totals, budget warning.  
**Dependencies:** M1-13; currency precision policy approved.  
**Acceptance criteria:** Decimal arithmetic only; JPY labels; ¥20,000 warning is soft; no currency mixing.  
**Tests:** Unit tests for quantities, empty members, boundary threshold.  
**Commit:** `feat(pricing): calculate card and group totals`

### M1-17 — International delivery allocation
**Scope:** Proportional JPY allocation and exact fee reconciliation.  
**Dependencies:** M1-16; approved largest-remainder allocation rules (whole JPY; stable member-ID tie-break).  
**Acceptance criteria:** Zero-order members receive zero; allocated sum exactly equals fee; deterministic results.  
**Tests:** Equal/unequal/zero subtotals and rounding edge cases.  
**Commit:** `feat(pricing): allocate international delivery`

### M1-18 — Local PHP fee allocation
**Scope:** Equal allocation among members with actual card orders.  
**Dependencies:** M1-16; approved largest-remainder allocation rules (PHP cents; stable member-ID tie-break).  
**Acceptance criteria:** No-card members pay zero; allocated sum exactly equals configured fee; deterministic.  
**Tests:** 1/2/3+ members and indivisible-cent cases.  
**Commit:** `feat(pricing): allocate local fee`

### M1-19 — Fee settings and order fee snapshot
**Scope:** Admin-configurable defaults and immutable order-level fee snapshot.  
**Dependencies:** M1-17, M1-18.  
**Acceptance criteria:** Only admins update fee settings; exact JPY/PHP fee values are snapshotted after final cart review and immediately before checkout begins; snapshot locks when checkout starts; abandoned checkout requires a new snapshot if items/quantities/fees change; historical values cannot drift.  
**Tests:** Permission, snapshot, fee-change regression tests.  
**Commit:** `feat(pricing): persist fee settings and snapshots`

### M1-20 — Group totals and selection overview API
**Scope:** Return per-member current batch totals and visible selections.  
**Dependencies:** M1-15 through M1-19.  
**Acceptance criteria:** All active members can see current order selections/totals; no lifetime totals included; currencies remain separate.  
**Tests:** Member visibility and total reconciliation.  
**Commit:** `feat(orders): expose shared order totals`

### M1-21 — Private lifetime spending foundation
**Scope:** Store/derive confirmed purchased PHP spending and current-order amount separately.  
**Dependencies:** M1-19; Frankfurter integration and freshness policy.  
**Acceptance criteria:** API returns only requesting member's confirmed history; dashboard PHP grand total equals confirmed lifetime PHP plus a clearly labeled current-order estimate converted using market PHP per JPY plus PHP local fee; estimate shows rate source/timestamp and is not an invoice or payable; if no rate is available, currencies remain separate.  
**Tests:** Cross-member access denied; no cross-currency addition.  
**Commit:** `feat(spending): add private spending summary foundation`

### M1-22 — Core responsive member UI
**Scope:** Sign-in, active order, add/edit/remove selection, group selections, totals, mobile layout.  
**Dependencies:** M1-05 through M1-20.  
**Acceptance criteria:** Mobile member flow usable; status and verification labels visible; JPY/PHP clear; UI restrictions match backend.  
**Tests:** Component/integration tests and responsive smoke test.  
**Commit:** `feat(ui): build responsive core ordering experience`

### M1-23 — Admin core UI
**Scope:** Member management view, order controls, fee settings, admin item edits.  
**Dependencies:** M1-08, M1-12, M1-19, M1-22.  
**Acceptance criteria:** Admin-only controls are hidden in UI and protected by API; transitions require confirmation; errors are actionable.  
**Tests:** Role-based UI tests plus API authorization tests.  
**Commit:** `feat(ui): add core admin order controls`

### M1-24 — MVP 1 integration and release hardening
**Scope:** End-to-end happy path, permission regression, PostgreSQL migration verification, release notes.  
**Dependencies:** All M1 stories.  
**Acceptance criteria:** Approved MVP1 journey passes; no known critical authorization/financial defects; setup guide complete.  
**Tests:** End-to-end order creation → selection → totals → Finalizing/Purchased lifecycle as approved.  
**Commit:** `release: prepare mvp 1 core ordering`

---

# MVP 2 — Catalog and invoices

**Release outcome:** Members search a permitted local catalog; prices/stock are revalidated; invoices, notifications, history, and detailed audit are available.

### M2-01 — Public-data and direct HTTP scope gate
**Scope:** Confirm direct HTTP access is limited to publicly available Hareruya product-listing data and document the six-field allowlist and no-bypass constraints.  
**Dependencies:** Product-owner review of applicable terms/access rules.  
**Acceptance criteria:** Public pages only; direct HTTP is the extraction mechanism; no login-only data, CAPTCHA/authentication bypass, or unrelated content; written go/no-go before production use.  
**Tests:** Review evidence/checklist; no code test.  
**Commit:** `docs: define public hareruya data scope`

### M2-02 — Direct HTTP extraction feasibility spike
**Scope:** Validate public-page extraction for the six permitted fields only.  
**Dependencies:** M2-01 go decision.  
**Acceptance criteria:** Accuracy and failure modes documented for public listing pages only; output is restricted to card name, price, stock, condition, language, and product URL; no prohibited fields or bypass behavior; disclaimer wording is approved.  
**Tests:** Fixture-based parser tests and sample validation.  
**Commit:** `spike(catalog): validate hareruya listing extraction`

### M2-03 — Catalog listing schema and freshness model
**Scope:** Catalog records, refresh runs, timestamps, unique key strategy.  
**Dependencies:** M2-02; listing identity decision.  
**Acceptance criteria:** Only approved public listing fields plus operational metadata are persisted; last-good data retained; stale status derivable; user-facing Hareruya data-change disclaimer is present wherever catalog data appears.  
**Tests:** Model/unique-key/freshness tests.  
**Commit:** `feat(catalog): add listing and refresh models`

### M2-04 — Public-listing HTTP client adapter
**Scope:** API adapter, typed result parsing, safe errors, bounded retries.  
**Dependencies:** M2-03; direct HTTP access approved.  
**Acceptance criteria:** Secrets server-side; malformed results rejected; no prohibited fields stored.  
**Tests:** Mocked HTTP success, timeout, malformed payload, rate limit.  
**Commit:** `feat(catalog): integrate public-listing client`

### M2-05 — Scheduled full catalog refresh
**Scope:** Run catalog refresh approximately every 48 hours.  
**Dependencies:** M2-04; scheduler/worker provider decision.  
**Acceptance criteria:** Job is observable/idempotent; failure preserves prior data; sanitized run status stored.  
**Tests:** Scheduler trigger and failed-run integration tests.  
**Commit:** `feat(catalog): schedule catalog refresh`

### M2-06 — Local catalog search API and UI
**Scope:** Search indexed local catalog by card name and relevant listing attributes.  
**Dependencies:** M2-03, M2-05.  
**Acceptance criteria:** Results show only allowed fields; source link opens Hareruya; stale marker visible; pagination supported.  
**Tests:** Search behavior, field allowlist, stale display.  
**Commit:** `feat(catalog): add local listing search`

### M2-07 — URL import resolution
**Scope:** Resolve a supplied Hareruya URL to catalog listing details when possible; otherwise retain manual path.  
**Dependencies:** M1-14, M2-04.  
**Acceptance criteria:** Host allowlist/SSRF controls; same selection interface as search; failed extraction marked unverified.  
**Tests:** Valid/invalid host, unavailable actor, malformed listing.  
**Commit:** `feat(catalog): resolve hareruya url imports`

### M2-08 — Selected listing daily refresh guard
**Scope:** Refresh a selected listing no more than once per calendar day.  
**Dependencies:** M2-04, M2-03; calendar timezone approved.  
**Acceptance criteria:** Concurrent requests do not trigger duplicate same-day fetches; cached result reused; timestamp visible.  
**Tests:** Boundary/timezone/concurrency tests.  
**Commit:** `feat(catalog): enforce daily listing refresh limit`

### M2-09 — Finalizing revalidation service
**Scope:** Revalidate every selected listing and compare current vs original price/stock.  
**Dependencies:** M2-08; stale-on-failure policy decided.  
**Acceptance criteria:** Original snapshots preserved; current values stored separately; no auto-removal/substitution; exact status output.  
**Tests:** Price up/down, out-of-stock, timeout, stale and manual-unverified cases.  
**Commit:** `feat(orders): revalidate selected listings`

### M2-10 — Admin finalization review UI
**Scope:** Display original/current values, timestamp, difference, stock, and admin disposition.  
**Dependencies:** M2-09.  
**Acceptance criteria:** Price decrease/increase/out-of-stock distinguishable with text; admin can proceed/skip/remove; unverified remains blocked from automation.  
**Tests:** UI states and disposition API tests.  
**Commit:** `feat(ui): add finalization review`

### M2-11 — FX calculation and estimate integration
**Scope:** Apply the immutable pre-checkout fee snapshot, retrieve and store a free JPY-to-PHP estimate from Frankfurter once at batch creation and again in the checkout-snapshot transaction, and provide an Admin-only actual-rate entry step after the order has been charged.  
**Dependencies:** M1-19; Frankfurter integration; Admin post-charge actual-rate entry workflow.  
**Acceptance criteria:** Fee snapshot is locked immediately before checkout; exactly one Frankfurter estimate is stored at batch creation and exactly one checkout estimate is stored in the checkout-snapshot transaction; no dashboard or background job refreshes them between checkpoints; estimates are clearly labeled approximate with capture type/source/timestamp; Admin can enter the actual PHP-per-JPY rate only after charge; final payable uses that entered rate, never a Frankfurter estimate; all calculations reproducible.  
**Tests:** Largest-remainder allocation examples, two-capture lifecycle tests, exactly-one-per-capture uniqueness tests, Frankfurter payload parsing tests, API-unavailable handling, post-charge rate-entry authorization/state tests, actual-rate conversion tests.  
**Commit:** `feat(pricing): snapshot checkout fees and calculate fx`

### M2-12 — Final invoice data model and authenticated invoice page
**Scope:** Create immutable final-invoice schema and authenticated invoice page; do not generate an invoice before checkout.  
**Dependencies:** M2-11.  
**Acceptance criteria:** Only FINAL invoice kind exists; no invoice can be generated while the order is Open, Finalizing, or still processing checkout; invoice preserves JPY line details and fee snapshot.  
**Tests:** Invoice snapshot immutability and currency presentation.  
**Commit:** `feat(invoices): add post-checkout final invoice model`

### M2-13 — Purchase confirmation and final invoice
**Scope:** After the order has been charged, Admin enters the actual payment rate (M2-11), then confirms the purchase, marks the order Purchased, and triggers final invoice generation.  
**Dependencies:** M2-11, M2-12.  
**Acceptance criteria:** Purchase confirmation idempotent; actual rate must already have been entered by an Admin after charge; rate entry and corrections are audited; invoice is generated only after purchase confirmation; final PHP payable correct; original JPY and pre-checkout fee snapshot preserved; order read-only.  
**Tests:** FX conversion, duplicate confirmation, correction policy.  
**Commit:** `feat(invoices): generate final invoices`

### M2-14 — Optional purchase reference
**Scope:** Admin may optionally record a receipt/reference for the charged purchase.  
**Dependencies:** Free-tier storage/provider decision, if upload is implemented.  
**Acceptance criteria:** Only authorized users can update; optional reference is access-controlled; no sensitive reference is public.  
**Tests:** Authorization and private asset access.  
**Commit:** `feat(purchase): add optional receipt reference`

### M2-15 — In-app notification model and event handlers
**Scope:** Persist notifications for required events.  
**Dependencies:** M2-09, M2-12, M2-13.  
**Acceptance criteria:** Correct recipients; routine catalog refresh emits no member notification; idempotent event handling.  
**Tests:** Event-to-recipient matrix.  
**Commit:** `feat(notifications): add in-app event notifications`

### M2-16 — Email provider adapter and delivery worker
**Scope:** Send purchase summaries through Gmail asynchronously.  
**Dependencies:** Gmail sender account approved; M2-15.  
**Acceptance criteria:** Gmail credentials stay server-side; delivery is attempted once and failures are not retried; sanitized logs; purchase state is unaffected by email failure.  
**Tests:** Mock Gmail success/failure/no-retry behavior.  
**Commit:** `feat(email): add invoice and notification delivery`

### M2-17 — Member invoice and notification UI
**Scope:** Invoice pages, notification list/read state, and optional purchase reference.  
**Dependencies:** M2-12 through M2-16.  
**Acceptance criteria:** Member sees only own final invoice; admin can inspect group invoices; no pre-checkout invoice exists; dashboard market-rate estimate is visually distinct from the final payable.  
**Tests:** Ownership/privacy and rendering tests.  
**Commit:** `feat(ui): add invoices and notifications`

### M2-18 — Archived order history
**Scope:** Member own history; admin full group history; soft archive behavior.  
**Dependencies:** M1-10, M2-12; archive/delete semantics approved.  
**Acceptance criteria:** Historical prices/fees/rates/invoices preserved; archived orders do not become active; audit retained.  
**Tests:** Role-scoped history and archive invariants.  
**Commit:** `feat(orders): add archived order history`

### M2-19 — Detailed audit log
**Scope:** Append-only audit events for required domain actions.  
**Dependencies:** Core action hooks; retention/deletion policy decision.  
**Acceptance criteria:** Actor/action/time/before-after available to admin; secret fields redacted; order deletion does not erase audit.  
**Tests:** Audit completeness and immutability tests.  
**Commit:** `feat(audit): add detailed order audit trail`

### M2-20 — MVP 2 integration and release hardening
**Scope:** End-to-end catalog-to-invoice journey, operational monitoring, release notes.  
**Dependencies:** All M2 stories.  
**Acceptance criteria:** Permission gate passed; stale fallback works; final invoice reconciles; email failure does not corrupt order.  
**Tests:** End-to-end search → select → revalidate → final cart review → fee snapshot → manual checkout/purchase → actual rate → final invoice.  
**Commit:** `release: prepare mvp 2 catalog and invoices`

---

# MVP 3 — Hareruya cart automation

**Release outcome:** Admin can manually launch a secure local agent to add exact approved listings to Hareruya's cart with oversight and recovery. Checkout/payment remain manual.

### M3-01 — Hareruya automation feasibility and policy gate
**Scope:** Confirm terms, login/session restrictions, automation acceptability, and no-bypass constraints.  
**Dependencies:** Product/legal review.  
**Acceptance criteria:** Written go/no-go; prohibited behavior documented; no automation if disallowed.  
**Tests:** Feasibility report.  
**Commit:** `docs: record hareruya automation feasibility`

### M3-02 — Dedicated browser and manual agent shell
**Scope:** Local Python agent starts manually and opens dedicated Playwright browser profile.  
**Dependencies:** M3-01; supported desktop OS/browser decision.  
**Acceptance criteria:** No auto-start; no public inbound listener; clear agent status; graceful shutdown.  
**Tests:** Local startup/shutdown smoke tests.  
**Commit:** `feat(agent): add manually launched browser agent`

### M3-03 — Agent pairing and authentication
**Scope:** Admin pairs/revokes an agent; agent authenticates outbound to cloud.  
**Dependencies:** M3-02; approved pairing/token design and transport.  
**Acceptance criteria:** Pairing expires; credential is scoped/revocable; secret is not logged; revoked agent cannot fetch tasks.  
**Tests:** Pair, expire, revoke, unauthorized task fetch.  
**Commit:** `feat(agent): add secure pairing and authentication`

### M3-04 — Agent heartbeat and connectivity UI
**Scope:** Report online/last-seen/readiness; show offline state.  
**Dependencies:** M3-03.  
**Acceptance criteria:** Agent offline does not block member web usage; status ages out correctly; no false online state.  
**Tests:** Heartbeat timeout and UI tests.  
**Commit:** `feat(agent): report agent connectivity`

### M3-05 — Processing session and task schema
**Scope:** Sessions, grouped processing tasks, idempotency keys, per-item states.  
**Dependencies:** M3-03; exact listing key/grouping approved.  
**Acceptance criteria:** Exact-match grouping only; ownership preserved; each task has stable ID and expected attributes.  
**Tests:** Grouping and idempotency constraints.  
**Commit:** `feat(agent): model cart processing sessions`

### M3-06 — Admin processing queue and controls
**Scope:** Start/pause/resume/skip/retry processing session and display item results.  
**Dependencies:** M3-05.  
**Acceptance criteria:** Only Admin can control; sequential order; retry/skip is explicit; no checkout control exists.  
**Tests:** State transition and authorization tests.  
**Commit:** `feat(ui): add cart processing controls`

### M3-07 — Dedicated browser login readiness
**Scope:** Launch the dedicated Playwright profile and detect whether manual Hareruya login is required.  
**Dependencies:** M3-02.  
**Acceptance criteria:** No credentials are stored or sent to cloud; admin manually logs in; agent waits until session is ready.  
**Tests:** Logged-out/logged-in/manual-login state cases.  
**Commit:** `feat(agent): support manual hareruya login`

### M3-08 — Manual login fallback and session handling
**Scope:** Prompt admin to log in manually and preserve the local browser session where possible.  
**Dependencies:** M3-07.  
**Acceptance criteria:** No automatic `.env` production fallback; agent waits for authenticated readiness; session data protected locally.  
**Tests:** Manual-login state machine and session persistence tests.  
**Commit:** `feat(agent): support manual hareruya login`

### M3-09 — Exact listing and variant verification
**Scope:** Navigate to exact listing and verify printing, language, condition, stock.  
**Dependencies:** M3-01, M3-05, M3-08; selectors/page structure validated.  
**Acceptance criteria:** Any mismatch or ambiguity blocks add-to-cart and requires admin intervention.  
**Tests:** Fixture pages for exact match, mismatch, missing fields, changed layout.  
**Commit:** `feat(agent): verify exact hareruya listing`

### M3-10 — Add-to-cart action and immediate verification
**Scope:** Select quantity, click Add to Cart, verify result, capture actual price.  
**Dependencies:** M3-09.  
**Acceptance criteria:** Sequential operation; item-level outcome recorded; no checkout/payment selector or action; ambiguous result pauses.  
**Tests:** Controlled browser fixtures; assert no checkout/payment interaction.  
**Commit:** `feat(agent): add verified items to cart`

### M3-11 — Cart inspection and reconnect recovery
**Scope:** Inspect actual cart after reconnect/resume before retry.  
**Dependencies:** M3-10.  
**Acceptance criteria:** Distinguish prior add success from currently present; no blind duplicate; admin resolves ambiguity.  
**Tests:** Cart persists, cart cleared, partial state, network disconnect.  
**Commit:** `feat(agent): recover and verify cart state`

### M3-12 — Pause/resume/retry/skip orchestration
**Scope:** Complete processing state machine and sequential queue execution.  
**Dependencies:** M3-06, M3-10, M3-11.  
**Acceptance criteria:** Successful item results survive later failure; pause stops before next action; resume inspects cart; retry requires safe state.  
**Tests:** Partial failure and resume integration tests.  
**Commit:** `feat(agent): add resilient processing controls`

### M3-13 — Actual cart price and audit integration
**Scope:** Persist price observed at successful add and all processing outcomes to audit.  
**Dependencies:** M3-10, M2-19.  
**Acceptance criteria:** Actual price and timestamps retained; audit records actor/agent and outcome; secrets/page data redacted.  
**Tests:** Persistence and audit tests.  
**Commit:** `feat(agent): record cart outcomes and prices`

### M3-14 — MVP 3 security and release hardening
**Scope:** Threat review, recovery drills, supported desktop setup guide, end-to-end test.  
**Dependencies:** All M3 stories and automation policy gate.  
**Acceptance criteria:** Agent revocation works; offline mode safe; no checkout/payment path; recovery does not duplicate; setup/incident docs complete.  
**Tests:** Full mocked end-to-end agent suite; manual supervised staging test only.  
**Commit:** `release: prepare mvp 3 cart automation`

---

## Cross-release dependency gates

| Gate | Must be resolved before |
|---|---|
| PRD/spec approval | Any implementation |
| Google OAuth/session and email normalization | M1-05 |
| Super Admin bootstrap and allowlist management | M1-06/M1-07 |
| Active-order definition and transition/rollback rules | M1-10/M1-12 |
| Manual selection required/unknown fields | M1-13/M1-14 |
| JPY/PHP largest-remainder allocation rules | M1-16 through M1-19 |
| Frankfurter integration and 0.400 fallback | M1-21 / M2-11 |
| Free-tier hosting/background worker/Gmail setup | M2-05/M2-16 |
| Public-data direct HTTP scope and Hareruya terms/access review | M2-01 |
| Hareruya listing identity | M2-03/M2-09/M3-05 |
| Calendar timezone and refresh failure policy | M2-08/M2-09 |
| Post-charge Admin actual-rate entry and final invoice trigger | M2-11/M2-13 |
| Optional purchase receipt storage policy | M2-14 |
| Archive/delete and audit retention | M2-18/M2-19 |
| Hareruya automation permission/login feasibility | M3-01 |
| Agent pairing/transport and supported desktop | M3-02/M3-03 |
| Manual Hareruya browser login/session recovery | M3-07/M3-08 |

## Suggested first implementation checkpoint

After approval, do not begin with the whole feature set. Start with:
1. M1-01 repository baseline.
2. M1-02 FastAPI configuration/health.
3. M1-03 PostgreSQL/Alembic baseline.
4. Review the first migration and auth/session design before proceeding.

This keeps early work reversible and surfaces deployment/configuration issues before business logic accumulates.
