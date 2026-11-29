# Orange Budol Cloud — Technical Specification

**Status:** Owner-approved implementation baseline
**Version:** 0.5
**Date:** 2026-11-29
**Implementation status:** Approved for coding
**Companion document:** `PRD.md`

## 1. Purpose and constraints

This document translates the interview requirements into an implementable technical design while preserving unresolved decisions as explicit TBDs. The proposed stack is Next.js + Tailwind CSS on Vercel, Python + FastAPI on Railway, Supabase PostgreSQL/free tier, SQLAlchemy/Alembic, Python + Playwright for the local agent, direct or approved HTTP extraction of Hareruya public listing fields, the free Frankfurter JPY-to-PHP API for estimates, and Google OAuth with a server-side allowlist.

### 1.1 Hard constraints
- One private group in MVP; group-scoped data model for future multi-group support.
- One active order at a time.
- Store JPY and PHP separately. A PHP grand-total estimate may combine them using a clearly labeled market JPY-to-PHP rate; the final payable uses the actual post-checkout rate.
- No unverified listing in automated cart processing.
- Card extraction may store only card name, language, condition, price, stock, and listing URL from publicly accessible Hareruya listing data. Never access login-only/non-public data or scrape images/artwork/descriptions/reviews/customer data.
- No authentication/CAPTCHA/access-control/anti-bot bypass.
- Local agent is manually launched; no cloud browser fallback.
- Agent must never click checkout or payment.
- Members cannot see other members' lifetime spending.
- Audit evidence must survive edits and order deletion/archive operations.

## 2. Proposed system architecture

```text
                    ┌──────────────────────────────┐
                    │        Web browser           │
                    │   Next.js + Tailwind UI      │
                    └──────────────┬───────────────┘
                                   │ HTTPS / JSON
                    ┌──────────────▼───────────────┐
                    │       FastAPI backend        │
                    │ AuthZ, orders, pricing,      │
                    │ catalog, invoices, audit    │
                    └──────┬──────────────┬────────┘
                           │              │
                 ┌─────────▼──────┐  ┌────▼────────────────┐
                 │ PostgreSQL     │  │ Background workers  │
                 │ SQLAlchemy /   │  │ Listing refresh,     │
                 │ Alembic        │  │ email, refresh jobs  │
                 └────────────────┘  └────┬────────────────┘
                                          │
                                    ┌─────▼──────┐
                                    │ Approved   │
                                    │ public     │
                                    │ extractor  │
                                    └────────────┘

       Admin desktop (outbound secure connection)
       ┌────────────────────────────────────────────┐
       │ Local Python agent                         │
       │ Playwright + dedicated browser            │
       └───────────────────────┬────────────────────┘
                               │ authenticated HTTPS
                               └──────────────► FastAPI
```

### 2.1 Cloud responsibilities
- Next.js: responsive UI, client-side form validation, display and interaction only.
- FastAPI: authoritative authentication/authorization, validation, business rules, calculations, state transitions, API, audit writes.
- PostgreSQL: canonical persistent records and transactional consistency.
- Background worker/scheduler: catalog refresh, selected-listing refresh, email delivery, notification fan-out.
- Approved public-listing extractor: extraction of the six permitted fields from publicly available product listings only; display the data-change disclaimer and respect site terms/access restrictions.
- Email provider: Gmail sender using the Super Admin account; no paid provider.

### 2.2 Local desktop responsibilities (MVP 3)
- Manually launched Python agent.
- Dedicated Playwright browser profile/session.
- Admin manually logs in to Hareruya inside the dedicated browser profile; credentials are not stored in the cloud.
- Pull/receive authorized cart-processing tasks from cloud.
- Execute exact listing checks and add-to-cart actions sequentially.
- Report item-level results and cart verification.
- No public inbound listener; desktop initiates outbound authenticated connections.
- No checkout/payment interaction.

## 3. Architectural decisions and unresolved choices

| Topic | Current position | Status |
|---|---|---|
| Frontend/backend/database/ORM/migrations | Next.js, FastAPI, PostgreSQL, SQLAlchemy, Alembic | Confirmed |
| Authentication | Google OAuth + server-side email allowlist | Confirmed; implementation library/session model TBD |
| Hosting | Vercel UI + Railway backend + Supabase PostgreSQL | Confirmed; free-tier limits only |
| Background jobs | Required for scheduled catalog refresh and email | Free-tier-compatible mechanism TBD |
| Email | Gmail account of the Super Admin | Confirmed; Gmail API/OAuth setup TBD |
| Listing lookup | Direct HTTP request for approved public fields | Confirmed; no CAPTCHA/anti-bot or access-control bypass |
| Local automation | Python + Playwright | Confirmed direction; browser/OS specifics TBD |
| Agent transport | Secure outbound connection | Polling vs WebSocket TBD |
| Agent identity | Must authenticate and be revocable | Pairing/credential design TBD |
| Catalog identity | Listing URL + language + condition; card name is display metadata | Confirmed |
| FX | Frankfurter estimate; fallback 0.400 PHP per JPY; Admin-entered charged PHP / grand JPY total | Confirmed; estimate capture policy is fixed at two checkpoints |
| File storage | Optional purchase receipts/references | Free-tier storage only; provider/access policy TBD |

Do not add Redis, a message broker, microservices, or a complex agent framework unless a demonstrated need justifies it.

## 4. Repository and application boundaries

Suggested logical structure (not a mandate to create every module immediately):

```text
/
├── frontend/                 # Next.js + Tailwind
├── backend/
│   ├── app/
│   │   ├── api/              # FastAPI routers
│   │   ├── auth/             # OAuth, sessions, allowlist
│   │   ├── models/           # SQLAlchemy models
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   ├── services/         # Business logic
│   │   ├── repositories/     # Persistence queries where useful
│   │   ├── integrations/     # listing extraction, email, storage
│   │   ├── workers/          # Scheduled/background tasks
│   │   └── core/             # Settings, security, errors
│   ├── alembic/
│   └── tests/
├── agent/                    # MVP 3 local Python agent
│   ├── client/
│   ├── browser/
│   ├── credentials/
│   └── tests/
├── docs/
│   ├── PRD.md
│   ├── spec.md
│   └── roadmap.md
└── README.md
```

Keep module boundaries proportional to actual complexity. Do not create empty abstractions or duplicate business rules in frontend and backend.

## 5. Core domain model

All entities should be group-scoped even though MVP initially provisions one group. Use UUID primary keys unless a concrete integration requires another key. Store timestamps in UTC; display in the user's local timezone. Store monetary values as fixed-precision decimals or integer minor units, never binary floating point.

### 5.1 Entities

#### `users`
- `id`
- `google_subject` (unique stable Google identity)
- `email` (normalized according to an approved policy)
- `display_name`
- `avatar_url` (optional; not required for core behavior)
- `is_active`
- `created_at`, `updated_at`

#### `groups`
- `id`
- `name`
- `created_at`

#### `group_memberships`
- `id`
- `group_id` FK
- `user_id` FK
- `role` enum: `SUPER_ADMIN`, `ADMIN`, `MEMBER`
- `status` (active/inactive)
- unique active membership per `(group_id, user_id)`

Do not accept role values from ordinary member-facing requests.

#### `email_allowlist`
- `id`
- `normalized_email` unique
- `status`
- `created_by`, `created_at`, `revoked_at`
- Optional role invitation metadata only if approved; role grant still requires trusted authorization.
- The Super Admin may add/remove Super Admin and Admin roles.
- Admins may add/remove regular Member allowlist entries but cannot grant privileged roles.

#### `orders`
- `id`, `group_id`
- `order_number` (group-scoped)
- `status` enum: `OPEN`, `FINALIZING`, `PROCESSING`, `PURCHASED`
- `opened_at`, `finalizing_at`, `processing_at`, `purchased_at`
- `created_by`, `purchased_by`
- `is_archived`, `archived_at`, `archived_by`
- Batch-detail records remain archived and available for three months; automated purge may occur after that period.
- `created_at`, `updated_at`

Enforce one active order per group with a database constraint/transactional guard. Define active statuses and transition rules explicitly before migration.

#### `order_items`
- `id`, `order_id`, `member_user_id`
- `card_name`
- `hareruya_url`
- `listing_key` nullable until a reliable identity is established
- `printing_identity` nullable
- `language` enum/string (Japanese, English, possibly Unknown pending decision)
- `condition` string/enum (source values need investigation)
- `quantity` positive integer
- `unit_price_jpy` decimal
- `stock_status`
- `original_price_jpy`
- `original_stock_status`
- `retrieved_at`
- `verification_status` enum (e.g. `VERIFIED`, `MANUAL_UNVERIFIED`, `STALE`; final vocabulary TBD)
- `current_price_jpy`, `current_stock_status`, `current_retrieved_at` nullable
- `admin_disposition` nullable (proceed/skip/remove; define semantics)
- `created_at`, `updated_at`

Retain the original snapshot even when current values are refreshed. Avoid overloading `verification_status` to represent freshness; freshness and verification are separate concepts.

#### `fee_settings`
Mutable group-level configuration: default international delivery fee JPY, local fee PHP, and budget threshold JPY. Changes are permission-checked and audited. The checkout-time order snapshot is stored separately.

#### `member_order_allocations`
- `id`, `order_id`, `member_user_id`
- `card_subtotal_jpy`
- `international_delivery_jpy`
- `local_fee_php`
- `final_payable_php` nullable until purchase
- calculation version and rounding metadata
- unique `(order_id, member_user_id)`

Store calculated outputs for invoice reproducibility, but make them reproducible from source item/fee/rate snapshots.

#### `order_fee_snapshots`
- `id`, `order_id`, `snapshot_version`, `international_delivery_fee_jpy`, `local_fee_php`
- `captured_at`, `captured_by`, `checkout_attempt_id`, `locked_at`, `invalidated_at`, `invalidation_reason`
- Immutable after checkout starts; a changed order/fee set before a retry requires a new snapshot version.

#### `market_exchange_rates`
- `id`, `order_id`, `capture_type` (`BATCH_CREATION` or `CHECKOUT`), `base_currency` (`JPY`), `quote_currency` (`PHP`), `rate`, `source_name` (`FRANKFURTER`), `retrieved_at`, `provider_date`
- Call the server-side Frankfurter endpoint `https://api.frankfurter.dev/v1/latest?base=JPY&quotes=PHP`. Store `rates.PHP` as the PHP-per-JPY estimate and no API key is required.
- If the request fails, times out, or returns no usable positive PHP rate, store the fallback `0.400` PHP per 1 JPY and label it as a fallback, not a Frankfurter result.
- One `BATCH_CREATION` estimate row is created for the batch at successful batch creation.
- A second `CHECKOUT` estimate row is created immediately before checkout starts, at the same transaction boundary as the fee snapshot.
- Enforce at most one row of each capture type per order.
- No additional scheduled or dashboard refresh may replace either estimate. Failed lookup may leave that estimate missing and display JPY/PHP separately, subject to the open availability-fallback decision.
- Retain rate history for explaining dashboard estimates; stale/unavailable rates must not be silently reused as current. No provider credential is needed.

#### `purchase_exchange_rates`
- `id`, `order_id`
- `php_per_jpy_rate` (PHP per 1 JPY), entered manually by an Admin only after the Hareruya order has been charged
- `source_description` / `payment_provider` (bank or payment provider identified by the Admin)
- `evidence_reference` (optional admin note or transaction reference; never store bank credentials or unnecessary sensitive receipt data)
- `applied_at`, `entered_by`, `charge_confirmed_at` (Admin attestation timestamp; the app does not independently verify the merchant/bank charge)
- `precision/rounding policy` metadata
- Corrections must be permission-checked and audited; preserve the previously applied value in audit history.

#### `catalog_listings`
- `id`
- `source` (Hareruya)
- `source_listing_key` nullable
- `card_name`
- `price_jpy`
- `stock_status`
- `condition`
- `language`
- `product_url`
- `retrieved_at`
- `last_refresh_attempt_at`
- `is_stale` or derive from timestamp/threshold
- unique key strategy TBD

Only the six approved fields plus operational metadata are stored.

#### `catalog_refresh_runs`
- `id`, `started_at`, `finished_at`, `status`
- `actor/source_run_id`
- counts and sanitized error summary

#### `notifications`
- `id`, `user_id`, `order_id`
- `type`, `payload` (strictly validated and non-secret)
- `read_at`, `created_at`
- delivery status metadata

#### `email_deliveries`
- `id`, `notification_id`, `recipient`
- provider message ID, status, attempts, last error (sanitized), sent timestamp

#### `invoices`
- `id`, `order_id`, `member_user_id`
- `kind` enum `FINAL` only; no invoice record is created before checkout is confirmed
- immutable invoice data snapshot or versioned line data
- `generated_at`, `sent_at`, `status`
- unique/version policy TBD

#### `purchase_receipts`
- `order_id`, `storage_path` or external reference
- `entered_by`, `created_at`
- access-controlled; storage provider and public/private delivery policy TBD

#### `audit_events`
- `id`, `group_id`, `order_id` nullable, `actor_user_id`
- `action`, `entity_type`, `entity_id`
- `before_data`, `after_data` JSON (allowlisted fields only; redact secrets)
- `occurred_at`, `request_id`
- append-only application permissions
- Batch-detail purge occurs after three months; lifetime totals and correction evidence remain.

#### MVP 3 automation entities
`agent_registrations`, `processing_sessions`, `processing_items`, `agent_heartbeats`:
- Agent registration: identity, status, last seen, credential hash/rotation metadata.
- Session: order, agent, started/ended, state, pause/resume.
- Processing item: order item/listing group, requested combined quantity, state, attempts, last outcome, actual price, timestamps.
- Heartbeat: connectivity status/time; retention policy TBD.

### 5.2 Relationships
- Group 1—N memberships, orders, fee settings, catalog scope (global catalog may be shared only if approved).
- Order 1—N order items, allocations, invoices, audit events, processing sessions.
- User 1—N memberships, owned order items, notifications, invoices, audit events.
- Order 1—0..1 purchase exchange rate (one authoritative rate per purchase unless correction/versioning is approved).
- Processing session 1—N processing items.

## 6. Authentication and authorization

1. Frontend redirects to Google OAuth using the chosen backend/session approach.
2. Backend validates OAuth response and stable Google subject.
3. Backend normalizes email according to an approved policy and checks allowlist.
4. Backend resolves/creates user and active group membership only when allowed.
5. Role is read from trusted database state, never request payload or browser storage.
6. Every API endpoint checks authenticated identity, active membership, role, group scope, and order status.
7. Use secure, HttpOnly, SameSite cookies if a cookie session is selected; CSRF protection is required for cookie-authenticated state changes. Token storage strategy remains to be selected.
8. Super Admin bootstrap secret/configuration must be server-side and must not be exposed in logs or frontend bundles.
9. Revoking allowlist/membership should invalidate access according to a defined session-revocation policy.

## 7. API design

Prefix: `/api/v1`. JSON over HTTPS. Use Pydantic schemas. Return consistent error shape with machine-readable `code`, safe `message`, and optional field errors. Pagination is required for history/audit/catalog endpoints.

### 7.1 Proposed endpoints

| Method | Endpoint | Purpose | Minimum authorization |
|---|---|---|---|
| GET | `/auth/me` | Current user, membership, role | Authenticated |
| POST | `/auth/logout` | End session | Authenticated |
| GET | `/group` | Current group summary | Member |
| GET | `/orders/active` | Active order and summary | Member |
| POST | `/orders` | Open new order | Admin |
| GET | `/orders/{id}` | Order details | Member |
| PATCH | `/orders/{id}/status` | Validated transition | Admin |
| GET | `/orders/{id}/items` | List selections | Member |
| POST | `/orders/{id}/items` | Add own selection | Member, Open |
| PATCH | `/orders/{id}/items/{item_id}` | Edit own selection; admin any | Owner or Admin, Open; Admin in Finalizing |
| DELETE | `/orders/{id}/items/{item_id}` | Remove selection | Owner or Admin, status rules |
| GET | `/orders/{id}/totals` | Group/member current totals | Member |
| GET | `/me/spending` | Own lifetime summary | Self only |
| GET | `/me/orders` | Own order history | Self |
| GET | `/admin/orders` | Group order history | Admin |
| GET/PATCH | `/admin/fees` | Read/update fee settings | Admin |
| GET | `/catalog/search` | Search local catalog | Member (M2) |
| POST | `/catalog/import-url` | Resolve/import URL | Member (M1/M2) |
| POST | `/orders/{id}/revalidate` | Revalidate selected listings | Admin (M2) |
| GET | `/orders/{id}/invoices` | List own invoices/admin all | Owner or Admin |
| POST | `/orders/{id}/invoices/generate` | Generate or regenerate a final invoice for a Purchased order only | Admin |
| GET | `/notifications` | Current user's notifications | Self |
| PATCH | `/notifications/{id}/read` | Mark read | Self |
| GET | `/orders/{id}/audit` | Audit history | Admin |
| POST | `/orders/{id}/checkout-snapshot` | Capture/lock fee snapshot immediately before checkout | Admin |
| POST | `/orders/{id}/actual-exchange-rate` | After charge, enter the locally charged PHP amount and optional payment-provider/reference details; backend calculates and stores `PHP amount / grand JPY total`; request is rejected unless Admin confirms the order has been charged | Admin |
| POST | `/orders/{id}/purchase-confirmation` | Confirm the charged purchase after an actual rate has been entered, mark Purchased, and trigger final invoice | Admin |
| POST | `/agent/pair` | Pair local agent | Admin (M3) |
| POST | `/agent/heartbeat` | Agent heartbeat | Paired agent |
| GET | `/agent/tasks/next` | Fetch next authorized task | Paired agent |
| POST | `/agent/tasks/{id}/result` | Report item result | Paired agent |
| POST | `/agent/sessions/{id}/control` | Pause/resume/retry/skip | Admin |

These are logical endpoints, not a final API contract. Request/response schemas, idempotency, pagination, and error codes should be defined story-by-story.

### 7.2 State transition validation
The backend owns transition validation. Initial intended path:
`OPEN → FINALIZING → PROCESSING → PURCHASED`

Do not accept arbitrary status assignment. Any rollback/reopen transition requires explicit product-owner approval and an audit event.

## 8. Card catalog and listing extraction

- The extraction mechanism may access only publicly available Hareruya product-listing pages/data; no login-only or otherwise non-public content. Direct HTTP parsing and an approved extraction service are implementation options, subject to terms review.
- Allowed extracted fields: card name, price, stock availability, condition, language, and product URL, plus operational metadata such as retrieval timestamp and refresh status.
- Do not scrape images, thumbnails, artwork, descriptions, reviews, customer information, or unrelated page content. Do not bypass authentication, CAPTCHA, rate limits, or anti-bot controls.
- Display this disclaimer wherever sourced listing data is shown: “Data is sourced from publicly available Hareruya listings. It may be incomplete or inaccurate and can change at any time. Verify price, stock, and listing details on Hareruya before checkout. Hareruya is the source of truth.”

### 8.1 Extraction contract
Only these source fields:
1. Card name
2. Price
3. Stock availability
4. Condition
5. Language
6. Hareruya product URL

Do not fetch or persist image URLs, thumbnails, artwork, descriptions, reviews, customer data, or unapproved fields.

### 8.2 Refresh workflow
- Scheduled full catalog refresh approximately every 48 hours.
- Selected listing refresh at most once per calendar day.
- Store retrieval time and refresh-run metadata.
- Use a database transaction/upsert strategy that does not erase the last known good record on a failed refresh.
- On extractor outage, serve cached data with a stale indicator.
- Avoid duplicate concurrent refreshes for the same listing/day using a database lock/unique refresh record.
- Define timezone for “calendar day” (recommended group timezone, confirm) and freshness threshold.

### 8.3 URL import
- Validate URL scheme and host against an explicit Hareruya allowlist to prevent SSRF/open redirect abuse.
- Do not fetch arbitrary URLs supplied by users.
- If supported extraction fails, allow manual entry of missing details.
- Persist source URL and mark manual fields unverified.
- Admin verifies manually during Finalizing.
- Unverified entries are ineligible for agent processing.

### 8.4 Identity and matching
A stable Hareruya listing identifier is not yet confirmed. Do not use card name alone as a unique key. Exact grouping must match listing/printing, language, and condition. If the source lacks a stable listing key, create a conservative canonical identity only after investigating the actual page structure; ambiguous records must not be merged or automatically processed.

## 9. Price and stock revalidation

1. On member selection, persist original price/stock snapshot and retrieval timestamp.
2. During Finalizing, admin initiates or confirms revalidation.
3. Backend obtains latest allowed source data subject to daily refresh limit.
4. Persist current values separately from original values.
5. Compare and display original/current price, retrieval timestamp, delta, and stock status.
6. Recalculate member and group totals using the agreed current-price basis.
7. Price decreases/increases/out-of-stock use the agreed visual status plus text.
8. Notify affected users only for Finalizing findings.
9. Admin chooses proceed/skip/remove; no automatic substitution.
10. Manual-unverified records require admin verification and remain blocked from automation until verified.

**Open:** Define whether a failed refresh blocks finalization, permits stale data with explicit override, or requires manual verification.

## 10. Financial calculation implementation

### 10.1 Numeric representation
- Use `Decimal` in Python and `NUMERIC(p,s)` in PostgreSQL.
- Never use binary floating-point for currency/rates.
- Every amount includes currency in schema/API/UI.
- JPY and PHP values are stored separately.
- Calculation functions are pure and unit-tested.

### 10.2 Card subtotals
For each member:
`S_i = Σ(unit_price_j × quantity_j)`

### 10.3 International delivery
For total `S = ΣS_i > 0`:
`raw_D_i = S_i / S × fee_JPY`

Allocate in whole JPY using the largest-remainder method. Compute exact proportional shares, floor each share to whole yen, then distribute remaining yen by descending fractional remainder. Break ties by ascending stable member ID. The result must satisfy `ΣD_i = fee_JPY`.

### 10.4 Local PHP fee
Divide the configured PHP amount equally among members with at least one included card order. Use two decimal places and the largest-remainder method: floor exact shares to cents, then distribute remaining cents by descending fractional remainder, breaking ties by ascending stable member ID. Members with no included cards receive zero; allocations must sum exactly to the configured fee.

### 10.5 FX conversion and final invoice
Store rates as `PHP per 1 JPY`.
`international_PHP_i = round_to_2dp((S_i + D_i) × rate_PHP_per_JPY)`
`final_PHP_i = international_PHP_i + local_fee_PHP_i`

For the lifetime-spending estimate, fetch and store Frankfurter JPY-to-PHP once at batch creation and once again immediately before checkout starts. Before checkout, use the batch-creation estimate. At checkout preparation, create the checkout estimate in the same transaction as the fee snapshot and then use it for subsequent checkout estimates. Never fetch or update the estimate at another point. Label both estimates as approximate and show Frankfurter plus the capture type and retrieval timestamp. For the final invoice, use the actual rate manually entered by an Admin only after the order has been charged by the bank/payment provider. Do not use either Frankfurter estimate as the final payment rate. Round the converted international member total to two PHP decimal places before adding the already allocated local fee share. Store:
- Original JPY subtotal
- JPY delivery allocation
- Applied rate and orientation
- Converted PHP international total
- PHP local fee share
- Final PHP amount
- Rate source/evidence and timestamp (Frankfurter estimate for estimates; Admin-entered payment-provider details and entry timestamp for actual rate)

The dashboard may display an estimated PHP grand total: confirmed lifetime purchased PHP plus the current-order JPY international amount converted at the market rate plus the current-order PHP local fee share. This is informational only, not an invoice or payable. If the market rate is unavailable, show confirmed PHP and current-order JPY separately. The final invoice must use the actual Admin-entered post-charge rate. The Admin rate-entry action is available only after the Admin attests that the charge has occurred; the application cannot independently verify the external charge. Purchase confirmation and final invoice generation require a valid saved actual rate.

### 10.6 Fee snapshots
Persist an immutable snapshot of the configured JPY international delivery fee and PHP local fee immediately before checkout begins, after the admin has reviewed and confirmed the final cart contents. Once checkout starts, the snapshot is locked and used for final allocation/invoicing. If checkout is abandoned and any order item, quantity, or fee changes before retry, invalidate the prior snapshot and create a new snapshot immediately before the next checkout attempt. Fee settings cannot be edited for that checkout attempt after the snapshot is locked.

## 11. Invoice generation

- No preliminary invoice is generated, persisted, displayed as an invoice, or sent before checkout.
- After the admin completes checkout and the order is charged on Hareruya, the Admin enters the actual payment rate using the post-charge rate-entry action. The Admin then confirms the order as Purchased; only then generate the final invoice.
- The final invoice includes member card lines, quantities, unit prices, line totals, card subtotal JPY, international delivery allocation JPY, actual PHP-per-JPY rate, converted international PHP amount, local PHP fee share, and final payable PHP.
- Optional receipt/reference data may be stored with the final purchase record.
- Invoice data must be immutable/versioned; regenerating after correction creates a new version or explicit correction record, not silent mutation.
- Email delivery is asynchronous and is attempted once; failed email must not roll back invoice or purchase state and must not be retried.
- PDF vs HTML invoice format remains to be decided. An authenticated invoice page is required by the product handoff; attachment format is TBD.

## 12. Notifications and email

- In-app notifications are persisted per user.
- Email is sent through Gmail using the Super Admin's existing Google account; no paid email provider is used.
- Notification creation is driven by domain events (status changed, invoice generated, price changed during Finalizing, stock unavailable, admin adjustment).
- Routine catalog refresh changes do not notify members.
- Out-of-stock during Finalizing notifies affected member and admin.
- Email is not retried after failure.
- Store sanitized delivery status and provider message ID; never store credentials/secrets in payload.
- No opt-out is required for the mandatory post-purchase summary.

## 13. Local automation agent protocol

### 13.1 Security model
- Agent initiates outbound HTTPS connections; no public inbound desktop port.
- Pairing is admin initiated and revocable.
- Launching the local Playwright agent does not pair or authenticate it automatically; the Agent waits for the Admin to pair it manually.
- The Admin logs in manually in the dedicated Hareruya browser profile. No Hareruya credential is sent to or stored by the cloud.
- Agent credential stored securely on desktop; backend stores only a hash/identifier where feasible.
- Use short-lived pairing challenge and scoped agent token/credential rotation (design proposal; approve before implementation).
- Agent can access only tasks for its paired group/order and only cart-processing operations.
- Do not send the Hareruya password or browser session secrets to the cloud.
- Do not log page contents or credentials beyond the minimum operational evidence.
- Authenticate and authorize every task/result.

### 13.2 Transport
Polling is a simpler initial option; WebSocket is not assumed. Agent requests the next task, reports heartbeat and result, and backs off on network errors. Final transport selection requires a feasibility/security review.

### 13.3 Task model and idempotency
Each task needs:
- Stable task ID and idempotency key.
- Order and processing session IDs.
- Exact listing identity and URL.
- Expected printing/variant, language, condition.
- Combined quantity for exact duplicate group.
- Expected price/snapshot.
- Task expiry and current state.

Agent result needs:
- Attempt count
- Outcome (`ADDED`, `FAILED`, `AMBIGUOUS`, `SKIPPED`, `NEEDS_REVIEW`)
- Verified variant attributes
- Actual displayed price
- Whether the Hareruya cart displays the card name, quantity, and total for the item after the action
- Timestamp and sanitized evidence summary

Do not blindly retry an action whose outcome is unknown. Inspect actual cart state first and ask admin when presence/identity cannot be determined.

### 13.4 Browser workflow
1. Admin starts agent manually.
2. Agent authenticates to cloud and reports readiness.
3. Agent opens dedicated browser profile.
4. Detect whether the dedicated browser has an active Hareruya session; if login is required, pause and prompt the Admin for manual login.
5. Closing the browser may clear the Hareruya cart. Before any resumed action, inspect the live cart.
5. Navigate to exact product URL.
6. Verify listing/printing, language, condition.
7. Select requested quantity.
8. Click Add to Cart.
9. Verify addition and record outcome/actual price.
10. Continue sequentially; pause on failure/ambiguity.
11. On reconnect/resume, inspect current cart before any re-add.
12. Never click checkout/payment.

### 13.5 Cart state distinction
Persist separate states for:
- Attempted
- Add action succeeded
- Observed in cart immediately after add
- Verified still present on later reconnect

Do not infer later cart persistence from an earlier successful add.

## 14. Audit logging

Audit events are written server-side in the same transaction as the domain change where practical. Record actor, action, entity, timestamp, before/after values, request ID, and relevant order. Redact secrets and unnecessary personal data. Application role cannot update/delete audit rows. Batch-detail records are archived for three months, then purged; lifetime totals and correction evidence are preserved.

## 15. Error handling and recovery

- Use consistent typed domain errors and safe API error responses.
- Validate order status and ownership in backend service layer.
- Use database transactions for item changes, fee allocation snapshots, order transitions, and purchase confirmation.
- Use idempotency keys for purchase confirmation, invoice generation, and agent task result submissions.
- Background job failure must preserve last successful catalog data and expose stale/error status.
- Email failure is logged once and is not retried; it does not affect invoice or purchase state.
- Agent network loss must not mark pending tasks successful.
- Unknown cart outcome must require inspection/manual decision before retry.
- Use bounded retries with backoff for transient network errors; no repeated credential retries.
- Never expose stack traces, OAuth tokens, passwords, Hareruya credentials, or agent credentials to users/logs.

## 16. Security and privacy requirements

- Enforce group scope and role checks on every backend request.
- Verify Google OAuth state/nonce and issuer/audience/signature using a maintained library.
- Protect sessions (secure, HttpOnly, SameSite cookies if selected; CSRF if cookie-based).
- Validate and normalize allowlist email carefully; define case/alias rules.
- Rate-limit authentication, URL import, catalog search, and agent endpoints.
- Restrict URL import to Hareruya hosts; prevent SSRF.
- Keep secrets in deployment secret manager/environment, not source control.
- Never put server secrets or agent credentials in frontend bundles.
- Protect optional receipt/reference uploads and use authorized access or signed URLs if private.
- Apply least privilege to database, worker, and agent credentials.
- Audit privileged actions and redact sensitive fields.
- Define backup, restore, retention, and incident procedures before production.
- Scraping/automation must comply with site terms, access controls, and applicable law.

## 17. Testing strategy

### 17.1 Backend unit tests
- Role/permission policy tests.
- Order transition matrix.
- Card line totals and group/member totals.
- JPY proportional allocation and exact reconciliation.
- PHP equal allocation and exact reconciliation.
- FX conversion and two-decimal PHP rounding; market-rate estimate source.
- Budget threshold warning.
- Listing exact-match/grouping rules.
- Freshness/daily refresh rules.
- Invoice snapshot generation.
- Private lifetime-spending authorization.

### 17.2 Backend integration tests
- Google auth callback/allowlist denial and approval (mock provider where appropriate).
- Database constraints for one active order.
- Member/admin item CRUD by order status.
- Transactional order transition and audit event.
- Catalog refresh upsert and failure preserving last good record.
- Notification/email outbox and retry behavior.
- Invoice persistence and purchase confirmation.

### 17.3 Frontend tests
- Member selection flow and validation.
- Responsive order dashboard.
- Role-gated UI (as UX only; backend remains authoritative).
- Currency labels, market-rate estimate presentation, and post-checkout final invoice presentation.
- Privacy: no other member lifetime totals in rendered/API data.

### 17.4 Agent tests (MVP 3)
- Agent authentication/revocation.
- Task idempotency and expiry.
- Browser selectors against controlled fixtures/test pages.
- Variant mismatch blocks Add to Cart.
- Add success vs cart presence verification.
- Disconnect/resume does not blindly duplicate.
- Hareruya manual-login and dedicated-session recovery.
- Explicit assertion that no checkout/payment action is present in the automation command surface.

### 17.5 Test principles
- Use PostgreSQL for integration tests where database behavior/constraints matter; SQLite is not a substitute for PostgreSQL-specific constraints.
- Mock listing extraction, email, Google, and Hareruya in automated tests.
- No live production cart or payment tests.
- Run focused tests for each story, then the relevant regression suite.
- Keep test data synthetic and credentials fake.

## 18. Deployment architecture

Cloud:
- Next.js frontend hosted on Vercel
- FastAPI backend hosted on Railway
- Supabase PostgreSQL on the free tier
- Scheduled/background worker
- Public-listing extraction integration
- Email provider
- Secret management and monitoring

Local:
- Manually launched agent
- Dedicated browser profile
- Dedicated browser manual login
- Local secure configuration

Use Vercel, Railway, and Supabase only under free-tier constraints. No paid plan or paid email provider may be selected. Keep dev/staging/prod configuration separated. Agent must not be reachable through a public inbound port.

## 19. Technical acceptance criteria

1. Unapproved Google accounts cannot read or mutate group data.
2. Role escalation through client payload is impossible.
3. At most one active order exists per group under concurrent requests.
4. Members can mutate only their own selections while Open.
5. Members cannot mutate selections in Finalizing/Processing/Purchased.
6. Admin changes are audited and preserve before/after evidence.
7. Currency values use decimal-safe arithmetic and explicit currency labels.
8. JPY whole-yen and PHP cent allocations use largest remainder with stable member-ID tie-breaks and reconcile exactly.
9. No invoice is generated or sent before checkout is confirmed.
10. Final invoice uses the recorded actual payment rate and preserves original JPY values.
11. Dashboard PHP grand total combines confirmed lifetime PHP with a clearly labeled current-order estimate using the market JPY-to-PHP rate; source and timestamp are visible.
12. Catalog records contain only approved public listing fields extracted from Hareruya plus necessary operational metadata.
13. Stale catalog data is visibly marked; failed refresh preserves last known good data.
14. Manual-unverified items are blocked from automation.
15. Exact variant/language/condition mismatch prevents cart addition.
16. Agent reconnect checks live cart state before retrying.
17. Agent command surface cannot perform checkout or payment.
18. Agent offline does not impair normal web app usage.
19. Member lifetime spending endpoint returns only the requesting member's data.
20. Audit/correction history remains after the three-month batch-detail purge.
21. Batch-detail data is unavailable after three months; lifetime totals remain.
22. Email failure is not retried and does not alter purchase confirmation.
23. The system does not require or provision paid hosting, database, or email plans.
24. Implementation proceeds within the approved free-tier-only baseline.

## 20. Technical spikes required before dependent implementation

1. Confirm direct HTTP public-listing extraction feasibility and no-bypass enforcement.
2. Test listing identity using exact URL, language, and condition.
3. Configure Google OAuth for the existing Admin Google account.
4. Verify Vercel/Railway/Supabase free-tier limits and persistence behavior.
5. Configure Gmail sending through the Super Admin account.
6. Test Playwright dedicated-profile launch, manual Hareruya login, and cart-clear recovery.
7. Test cart evidence showing card name, quantity, and total.
7. Hareruya dedicated-profile login and manual recovery feasibility.
8. Secure agent pairing and transport prototype.
9. Frankfurter JPY-to-PHP estimate integration and stale/missing-rate fallback policy.

## 21. Implementation authorization

This technical specification is approved as the implementation baseline. Any paid hosting, database, email, or external-service plan remains prohibited until explicitly approved.

Technical implementation choices that do not change the approved product behavior may be resolved during development. Any change to the agent trust model, public-data scraping scope, FX calculation, order lifecycle, or user-visible financial rules should be brought back for owner review.
