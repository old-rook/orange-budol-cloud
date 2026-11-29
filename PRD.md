# Orange Budol Cloud — Product Requirements Document

**Status:** Owner-approved implementation baseline
**Version:** 0.5
**Date:** 2026-11-29
**Source of truth:** Product-owner interview
**Implementation status:** Approved for coding

## 1. Executive summary

Orange Budol Cloud is a private, collaborative web application for around 8–10 Magic: The Gathering players who place Hareruya singles in shared batches. It replaces a shared Google Sheet with a shared order workspace that accepts Hareruya card URLs, retrieves public listing details, calculates running subtotals and fees, displays close-out price/stock changes, records the final purchase, and (in the automation release) lets an Admin-controlled local assistant add approved items to Hareruya's cart.

The application coordinates the group's order. It is not an ecommerce marketplace, payment processor, checkout bot, or shipment tracker. Hareruya remains the merchant and the admin manually completes checkout and payment.

The product is planned in three separately scoped releases:
1. **MVP 1 — Core ordering**
2. **MVP 2 — Catalog and invoices**
3. **MVP 3 — Hareruya cart automation**

## 2. Problem statement

Today, members find cards on Hareruya, paste URLs into a shared Google Sheet, manually enter variant/condition/language/quantity/price, and rely on spreadsheet formulas for subtotals and fees. The admin then opens each listing, selects the correct variant and quantity, adds it to Hareruya's cart, and manually checks out.

This workflow is repetitive and vulnerable to transcription errors, stale prices/stock, variant mismatches, unclear cost allocation, and poor visibility into the current group order.

## 3. Product vision

Provide one trusted place where a small MTG group can coordinate a monthly-ish Hareruya singles order, understand who selected what, see transparent running totals, and give the admin a safe, auditable process for preparing the real merchant cart.

**Suggested tagline:** “Your group's next big card haul, organized.”

## 4. Target users and roles

### 4.1 Group model
- MVP supports one private group of approximately 8–10 users.
- Design the data model so multiple independent groups can be supported later.
- Only one active group order may exist at a time.
- A new order may be opened once the previous order reaches **Purchased**.
- The 20,000 JPY batch total is a soft warning limit. Reaching it turns the displayed total red; it does not block additions.
- Members can see one another's current order selections and batch running totals.
- No shipment, physical distribution, or payment-settlement tracking is required.

### 4.2 Roles
- **Super Admin:** Initially the product owner's Google account, established through trusted server-side configuration. Can appoint/remove admins and manage application-wide settings.
- **Admin:** Manages all selections, fees, order transitions, finalization, invoices, order history, and the local cart-processing workflow. Cannot appoint/remove admins.
- **Member:** Manages own selections while an order is Open; sees group selections/current batch totals; sees own history, invoices, and private lifetime spending only.

No user may grant themselves a role.

## 5. Goals and non-goals

### 5.1 Goals
1. Replace the shared spreadsheet for current group-order coordination.
2. Make ownership, card variant, language, condition, quantity, and price explicit.
3. Give members shared visibility into the active order and group totals.
4. Calculate JPY card subtotals and proportional international delivery allocations, plus PHP local fee allocations.
5. Preserve historical prices, fees, exchange rates, invoices, and audit events.
6. Make stale/unverified catalog information visible, disclose that Hareruya listing data may change at any time, and prevent unverified items from automated cart processing.
7. Provide a clear admin-controlled lifecycle from Open through Purchased.
8. In MVP 3, reduce repetitive cart entry without automating checkout or payment.

### 5.2 Non-goals
- Ecommerce, marketplace, or public user registration.
- Payment collection, payment processing, or settlement tracking.
- Automated Hareruya checkout or payment.
- Shipment tracking or physical card distribution.
- Sealed products.
- Automatic card substitutions.
- Scraping images, artwork, descriptions, reviews, customer data, or other unapproved content.
- Cloud-hosted browser automation or automatic cloud fallback.
- Mobile checkout/payment automation.

## 6. Primary user journeys

### 6.1 Join the private group
1. User signs in with Google.
2. Server verifies the authenticated email against a manually maintained allowlist.
3. If allowed, the user is associated with the group and receives the permitted role.
4. If not allowed, access to group data is denied.
5. Role assignment is controlled by trusted server-side/admin workflows, never by client-supplied role values.

### 6.2 Add a card while an order is Open
1. Member searches the local catalog (MVP 2) or pastes a Hareruya URL (manual foundation in MVP 1).
2. The app presents the shared selection form regardless of entry path.
3. Member records listing URL, card/printing identity where available, language, condition, quantity, price, and stock snapshot.
4. The app calculates the line total and updates member/group running totals.
5. Duplicate entries are allowed; each member retains ownership and quantity.

### 6.3 Finalize an order
1. Admin notifies the group manually before closing submissions.
2. Admin changes the order from Open to Finalizing.
3. Members become read-only; admin can edit/remove any item and adjust quantities.
4. Selected listings are revalidated against current price and stock.
5. Differences are shown against original snapshots; no item is silently removed or substituted.
6. Admin decides whether each affected item proceeds, is skipped, or is removed.
7. No invoice is generated before checkout. After the admin completes checkout and records the purchase, the system generates the final invoice.

### 6.4 Transfer items to Hareruya (MVP 3)
1. Admin launches the local agent and starts a transfer session.
2. Agent checks connectivity and browser readiness.
3. For each grouped listing, it verifies exact variant/language/condition, selects combined quantity, adds to cart, and verifies the result.
4. Failures or ambiguity pause for admin intervention.
5. The agent never clicks checkout or payment.
6. On resume/reconnect, it inspects the actual cart to avoid duplicate additions.

### 6.5 Confirm purchase
1. Admin manually checks out and pays on Hareruya.
2. Immediately before starting checkout, the admin confirms the final cart contents and the system snapshots the configured JPY and PHP fees for this order. The snapshot becomes immutable once checkout starts.
3. Admin manually completes checkout/payment on Hareruya. Once the order has been charged, the Admin enters the actual bank/payment-provider exchange rate in the app.
4. The app computes each member's final PHP payable amount and generates the final invoice only after checkout/purchase is confirmed.
5. Order becomes read-only and a new order may be opened.

### 6.6 Review history and personal spending
- Members can view their own past purchased orders, selections, and invoices.
- Admins can view full group order history.
- Each member sees a PHP grand total combining confirmed lifetime spending with an explicitly labeled estimate for the current order. The current-order JPY amount is converted using a market JPY-to-PHP rate; the estimate is not a payable amount and is replaced by the actual purchase amount after checkout.
- Members cannot see other members' lifetime spending; admins do not automatically receive this access.

## 7. Functional requirements

Priority notation: **M1** = MVP 1, **M2** = MVP 2, **M3** = MVP 3.

### 7.1 Authentication, membership, and permissions
- **FR-001 (M1):** Support Google Sign-In; no local password system.
- **FR-002 (M1):** Require server-side email allowlist approval in addition to Google authentication.
- **FR-002A (M1):** The Super Admin may add/remove other Super Admins or Admins and manage the allowlist.
- **FR-002B (M1):** Admins may add or remove regular users, but cannot grant Super Admin or Admin roles.
- **FR-003 (M1):** Deny unapproved users access to all group data.
- **FR-004 (M1):** Bootstrap the Super Admin through trusted server-side configuration.
- **FR-005 (M1):** Support Super Admin, Admin, and Member roles with the permissions in §8.
- **FR-006 (M1):** Prevent self-assignment or client-side escalation of roles.
- **FR-007 (M1):** Support one group in MVP while retaining group scoping in the data model.

### 7.2 Group orders and lifecycle
- **FR-010 (M1):** Permit at most one active order for the group.
- **FR-011 (M1):** Support Open, Finalizing, and Purchased statuses. Processing may be a review state used during MVP 3 rather than a separate overall order status.
- **FR-012 (M1):** Permit members to add/edit/remove their own items only while Open.
- **FR-013 (M1):** Lock member edits in Finalizing and Purchased.
- **FR-014 (M1):** Permit admins to manage all selections in Open and Finalizing.
- **FR-015 (M1):** Permit admins to move orders through valid transitions; record every transition.
- **FR-016 (M1):** Allow a new order only after the previous order reaches Purchased.
- **FR-017 (M1):** Keep Purchased orders read-only.
- **FR-018 (M2):** Allow members to browse their own purchased-order history; admins can browse all group history.
- **FR-019 (M2):** Allow admin archival/deletion controls only with retained audit evidence; exact deletion semantics require approval.
- **FR-019A (M2):** Purchased batches remain accessible in archive for three months. After three months, batch-detail data may be purged while confirmed lifetime-spending totals and required aggregate/correction history remain available.

### 7.3 Card selection
- **FR-020 (M1):** Support individual MTG singles only.
- **FR-021 (M1):** Record card name, Hareruya URL, printing/variant identity where available, language, condition, quantity, unit price, stock status, original price snapshot, retrieval time, and verification status.
- **FR-022 (M1):** Support Japanese and English language values.
- **FR-023 (M1):** Allow duplicate cards and duplicate URLs; retain each member's independent entry.
- **FR-024 (M1):** Calculate line total as unit price × quantity.
- **FR-025 (M1):** Preserve original price and stock snapshots.
- **FR-026 (M1):** Allow manual URL entry; if details are manually supplied, label them unverified.
- **FR-026A (M1):** When automatic lookup fails, preserve the URL and allow Admin or Member to manually enter card name, language, condition, quantity, unit price, and stock/availability.
- **FR-027 (M1):** Do not allow unverified listings to proceed to automated cart processing.
- **FR-028 (M2):** Provide local catalog search populated from approved public-listing extraction.
- **FR-029 (M2):** Allow URL import and catalog search to lead to the same selection flow.
- **FR-030 (M2):** Visually mark cached data stale when refresh is unavailable or older than the freshness threshold.
- **FR-031 (M2):** Group identical listings in the admin processing view only when listing/printing, language, and condition match exactly; preserve member ownership and separate invoice calculations.

### 7.4 Scraping and catalog
- **FR-040 (M2):** Extract approved fields from publicly available Hareruya product listings only.
- **FR-041 (M2):** Extract card name, price, stock availability, condition, language, and product URL. Do not access login-only or otherwise non-public data, or scrape/store/display images, thumbnails, artwork, descriptions, reviews, customer information, or other content.
- **FR-041A (M2):** Direct HTTP requests may be used to read publicly visible Hareruya product pages in the same way a browser can view them. No login bypass, CAPTCHA bypass, access-control bypass, or non-public page access is allowed.
- **FR-041B (M2):** Card catalog identity means the exact listing URL plus selected language and condition, with the extracted card name retained for display. The app must not merge same-named cards by name alone.
- **FR-042 (M2):** Refresh the catalog approximately every 48 hours.
- **FR-043 (M2):** Refresh an individual selected listing at most once per calendar day; reuse that day's latest result.
- **FR-044 (M2):** Store retrieval timestamps and expose freshness to users.
- **FR-045 (M2):** Continue to display cached entries during extraction failure, visibly marked stale.
- **FR-046 (M2):** Access only publicly available Hareruya product-listing data; respect access restrictions and rate limits; do not bypass authentication, CAPTCHA, or anti-bot controls.
- **FR-047 (M2):** Display a clear disclaimer wherever scraped listing data is shown: “Data is sourced from publicly available Hareruya listings. It may be incomplete or inaccurate and can change at any time. Verify price, stock, and listing details on Hareruya before checkout. Hareruya is the source of truth.” Production use remains subject to applicable terms and permission review.

### 7.5 Pricing and fees
- **FR-050 (M1):** Maintain JPY card prices and JPY international delivery separately from PHP local shipping/tip.
- **FR-051 (M1):** Allow the Admin to configure the Japan postage fee for the batch.
- **FR-052 (M1):** Allocate international delivery proportionally to each member's card subtotal.
- **FR-053 (M1):** Allow the Admin to configure a fixed local fee before purchase and modify it afterward if needed.
- **FR-054 (M1):** Divide the local fee equally among members with actual card orders; members with no cards pay zero.
- **FR-055 (M1):** Ensure allocation rounding/remainders reconcile exactly to the configured fee.
- **FR-055A (M1):** Allocate JPY international delivery in whole yen using the largest-remainder method; allocate PHP local fees to two decimal places using the largest-remainder method. For tied remainders, use ascending stable member ID. Each allocation must reconcile exactly to its configured fee.
- **FR-056 (M1):** Snapshot configured JPY and PHP fees immediately before checkout begins, after the final cart contents have been reviewed. Freeze the snapshot once checkout starts; if checkout is abandoned and the order contents or fees change before a retry, invalidate and recreate the snapshot before the next checkout attempt.
- **FR-057 (M1):** Display the group batch total in red when it reaches or exceeds ¥20,000; do not block additions.
- **FR-058 (M1):** Show original snapshot and current price totals distinctly when current prices are available.
- **FR-059 (M2):** Revalidate prices and stock during Finalizing and recalculate totals.
- **FR-060 (M2):** Show original price, current price, retrieval time, and difference.
- **FR-061 (M2):** Use green for price decreases, orange for increases, and red for out-of-stock status, with text labels as well.
- **FR-062 (M2):** Do not automatically remove or substitute any item.

### 7.6 Exchange rate and invoices
- **FR-070 (M2):** Do not present a market-rate estimate as the actual payment rate.
- **FR-070A (M2):** Fetch and record the Frankfurter JPY-to-PHP estimate when a batch is created.
- **FR-070B (M2):** Fetch and record the estimate again when the Admin starts the checkout process, immediately alongside the fee snapshot.
- **FR-070C (M2):** Do not refresh or reuse another estimate between those two checkpoints; preserve both recorded estimates for history and clearly label the checkout estimate as approximate.
- **FR-070D (M2):** If Frankfurter is unavailable, use 0.400 PHP per 1 JPY as the fallback estimate.
- **FR-072 (M2):** After Hareruya checkout is completed and the order has been charged, allow an Admin to manually enter the actual PHP-per-JPY exchange rate charged by the bank/payment provider. The rate must not be entered or treated as actual before the charge occurs.
- **FR-072A (M2):** The Admin may enter the total PHP locally charged for the batch and the app must calculate the actual rate as `charged PHP / grand JPY total`, including the approved JPY card and delivery total. For example, PHP 400 divided by JPY 1,000 produces 0.400 PHP per JPY.
- **FR-073 (M2):** Compute the PHP value of the member's JPY international total using the Admin-entered actual rate, then add that member's PHP local fee allocation.
- **FR-074 (M2):** Preserve original JPY amounts and the applied rate.
- **FR-075 (M2):** Generate and send only the final invoice after the order has been charged, the Admin has entered the actual payment exchange rate, and the Admin confirms the order as Purchased. No preliminary invoice or invoice document is generated before checkout.
- **FR-076 (M2):** The final purchase record includes line items, quantities, unit prices, line totals, JPY card subtotal, JPY delivery allocation, PHP local fee allocation, actual PHP-per-JPY rate, final PHP amount, and an optional receipt/reference.
- **FR-077 (M2):** Store an optional receipt/reference for the purchase.

### 7.7 Budget warning
- **FR-080 (M1):** Display a soft warning at/above the approximately ¥20,000 group target.
- **FR-081 (M1):** Do not prevent additions or automatically remove cards.
- **FR-082 (M2):** During Finalizing, use refreshed prices for the current budget warning while retaining original-snapshot comparison.

### 7.8 Notifications
- **FR-090 (M2):** Send a purchase-completion summary by email only after the Admin confirms that the batch was purchased.
- **FR-090A (M2):** Email is sent through Google using the Super Admin's Gmail account, with no paid email provider.
- **FR-090B (M2):** Failed email delivery is not retried and does not change or delay purchase confirmation.
- **FR-091 (M2):** Each paid-batch summary must include the member's exact orders and quantity outcomes, the price-down/price-up/OOS/incomplete flags, the member's JPY subtotal including proportional Japan postage, the estimated PHP conversion using the latest free Frankfurter market estimate, and the equally divided local fee.
- **FR-092 (M2):** Green items remain included and must appear in the post-purchase summary even though their price decreased.
- **FR-093 (M2):** Do not send routine catalog price-change or status notifications before purchase is confirmed.

### 7.9 Audit
- **FR-100 (M2):** Record actor, action, timestamp, and before/after values where applicable.
- **FR-101 (M2):** Audit card additions, edits, quantity changes/removals, fee changes, order transitions, revalidation results, cart processing attempts/outcomes, and purchase confirmation.
- **FR-102 (M2):** Retain audit records independently of editable order data.

### 7.10 Local cart automation
- **FR-110 (M3):** Provide a manually launched local Python/Playwright agent; no automatic Windows startup.
- **FR-111 (M3):** Use a dedicated Hareruya browser session.
- **FR-112 (M3):** The Admin manually logs in to Hareruya in a dedicated browser profile; browser credentials are not sent to or stored by the cloud.
- **FR-113 (M3):** Never hardcode, expose, or log credentials; `.env` is for local development only and not an automatic production fallback.
- **FR-114 (M3):** Communicate securely with the cloud backend without exposing the desktop/browser to the public internet.
- **FR-115 (M3):** Process sequentially and show per-item outcomes; support pause/resume, retry, skip, and individual-item recovery.
- **FR-116 (M3):** Verify exact listing/printing, language, and condition before adding.
- **FR-117 (M3):** Verify each add-to-cart action and record actual price used.
- **FR-118 (M3):** Distinguish “successfully added” from “verified still present in cart.”
- **FR-119 (M3):** On reconnect/resume, inspect the actual cart before re-adding; never assume cart persistence.
- **FR-120 (M3):** Never click checkout or payment.
- **FR-121 (M3):** If agent is offline, web app remains usable; cart processing waits for agent availability. No cloud fallback.

## 8. Permissions matrix

| Capability | Super Admin | Admin | Member |
|---|---:|---:|---:|
| View active group selections and batch totals | Yes | Yes | Yes |
| Add/edit/remove own items while Open | Yes | Yes | Yes |
| Manage any member's items | Yes | Yes | No |
| Change order status / finalize | Yes | Yes | No |
| Configure fees and purchase references | Yes | Yes | No |
| Process Hareruya cart (M3) | Yes | Yes | No |
| View full group order history | Yes | Yes | No |
| View own archived orders/invoices | Yes | Yes | Yes |
| View own lifetime spending | Yes | Yes | Yes |
| View another member's lifetime spending | No automatic access | No automatic access | No |
| Appoint/remove admins | Yes | No | No |
| Manage application-wide settings | Yes | No | No |

**Note:** Super Admin inherits operational admin capabilities; exact handling of Super Admin's own member-level history follows the same privacy boundary unless separately approved.

## 9. Order lifecycle

| Status | Member permissions | Admin permissions | Meaning |
|---|---|---|---|
| Open | Add/edit/remove own items | Manage all items | Submissions active |
| Finalizing | Read-only | Edit/remove items; revalidate | Submissions locked; admin review |
| Processing (MVP 3 state) | Read-only | Operate cart agent; review Green/Orange/Yellow/Red findings | Approved selections being transferred to the Hareruya cart |
| Purchased | Read-only | Confirm completed checkout/purchase; enter actual PHP charge rate; view history | Checkout/payment manually completed; paid-batch summary may be sent; immutable order |

No automatic deadline exists. Admin notifies the group manually and starts Finalizing. A new order can open after Purchased. Shipment/delivery statuses are out of scope.

## 10. Financial and business rules

### 10.1 Card subtotal
For member `i`:
`S_i = Σ(unit_price_j × quantity_j)`

### 10.2 International delivery allocation (JPY)
For `S_total > 0`:
`D_i = (S_i / S_total) × international_delivery_fee`

A member with no cards receives zero. Currency remains JPY. Allocate in whole JPY using the largest-remainder method: calculate exact proportional shares, floor each share to whole yen, then distribute remaining yen to members in descending fractional-remainder order. Break ties by ascending stable member ID. The final allocations must sum exactly to the configured fee.

### 10.3 Local shipping/tip allocation (PHP)
Divide the configured local fee equally among members with at least one actual card order. Allocate to two decimal places using the largest-remainder method: floor each exact share to cents, then distribute remaining cents by descending fractional remainder; break ties by ascending stable member ID. Members with no cards receive zero, and allocations must sum exactly to the configured fee. PHP remains separate from JPY.

### 10.4 Final payable
After purchase:
`member_final_PHP = (member_JPY_card_subtotal + member_JPY_delivery_allocation) × actual_payment_rate + member_PHP_local_fee_share`

Store the rate as PHP per 1 JPY. For the current-order estimate, use the free Frankfurter JPY-to-PHP market estimate and show Frankfurter as the source together with the retrieval timestamp. The estimate is approximate and not guaranteed accurate. For the final payable, use the actual rate manually entered by the Admin after the order has been charged by the bank/payment provider. Keep the Frankfurter estimate and actual charged rate as separate values; never substitute one for the other.

Fetch one estimate when the batch is created and one estimate immediately before checkout starts. The first estimate is the batch-creation estimate; the second is the checkout estimate. Use the current relevant estimate for displayed totals, but do not silently replace or merge it with the actual post-charge rate.

### 10.5 Invoice timing
- No preliminary invoice is generated or sent before checkout.
- Generate the final invoice only after the order has been charged, the Admin enters the actual payment rate, and the Admin confirms checkout/purchase.
- The final invoice preserves original JPY values, actual rate, PHP conversion, local PHP allocation, and final PHP payable.

### 10.6 Lifetime spending grand total and estimate
- Confirmed lifetime spending is the sum of the member's final PHP amounts from purchased orders.
- A confirmed purchase updates lifetime spending when it is first confirmed. Later actual-rate or purchase corrections may update the affected member's lifetime spending; active estimates and intermediate corrections must not inflate lifetime totals.
- While an order is active and before the actual payment rate is known, estimate its PHP value using the appropriate recorded Frankfurter JPY-to-PHP estimate expressed as PHP per 1 JPY: `(member_JPY_card_subtotal + member_JPY_delivery_allocation) × market_rate + member_PHP_local_fee_share`. Before checkout, use the batch-creation estimate; immediately before checkout starts, refresh and use the checkout estimate.
- Display the PHP grand total as `confirmed_lifetime_PHP + estimated_current_order_PHP`. Clearly label the current-order component and grand total as estimates; show Frankfurter as the market-rate source and show whether it was captured at batch creation or at checkout.
- The estimate is informational only, is not an invoice or amount due, and is replaced by the confirmed actual PHP amount after checkout. If a market rate is unavailable, display confirmed lifetime PHP and the unconverted current-order JPY separately rather than inventing a rate.

### 10.7 Budget warning
Approximately ¥20,000 is a soft operational target, not a guaranteed customs/tax exemption or hard limit. At or above the target, display the group batch card total in red. Never block or auto-remove cards.

## 11. Non-functional requirements

- **Security:** Server-side authorization on every protected operation; no trust in client role claims; secure OAuth/session handling; secrets never reach browser or logs.
- **Privacy:** Member lifetime totals are private to that member; group order visibility is limited to approved members.
- **Integrity:** Use transactional updates for order transitions, fee snapshots, allocations, and purchase confirmation.
- **Auditability:** Preserve immutable audit evidence independently from editable order data.
- **Reliability:** Cached catalog data remains viewable during extraction failure, visibly marked stale.
- **Freshness:** Enforce approximately 48-hour catalog refresh and at-most-once-per-calendar-day listing refresh.
- **Usability:** Responsive member workflows; admin processing is desktop-focused; financial currencies are always labeled.
- **Safety:** Cart automation is local, sequential, manually initiated, recoverable, and prohibited from checkout/payment.
- **Maintainability:** Keep MVP boundaries clear; small testable increments; avoid premature multi-group UI/operations while preserving group-scoped data.
- **Compliance:** Scraping and browser automation must be reviewed against Hareruya terms, access restrictions, and applicable law before production use.

Specific numeric performance, availability, backup, retention, and recovery-time targets are not yet defined.

## 12. MVP releases and exclusions

### MVP 1 — Core ordering
Includes Google authentication, email allowlist, roles/permissions, one group/one active order, manual card URL entry foundation, selection CRUD, order lifecycle, fee calculations, running totals, private lifetime-spending data foundation, purchased-order history foundation, and responsive member UI.

Excludes catalog extraction, scheduled refresh, revalidation automation, paid-batch summaries, detailed audit UI, and Hareruya automation unless explicitly reprioritized.

### MVP 2 — Catalog and invoices
Includes catalog extraction, scheduled refresh, local search, selected-listing refresh, Finalizing revalidation, paid-batch summaries, archived order browsing, and detailed audit log.

### MVP 3 — Hareruya automation
Includes local agent, manual startup, dedicated browser, manual Hareruya login fallback, exact variant checks, cart addition, pause/resume, recovery, cart persistence verification, and actual cart price recording.

**Global exclusions:** automated checkout/payment, payment settlement tracking, shipment tracking, sealed products, cloud browser fallback, and scraping prohibited content.

## 13. Success criteria

Proposed measurable outcomes (targets require owner confirmation):
1. Members can submit and review selections without using the shared Google Sheet.
2. Every saved selection has a member owner, quantity, URL, and price/verification snapshot.
3. Group and member subtotals recalculate consistently after every permitted change.
4. International fee allocations reconcile exactly to the configured JPY fee.
5. Local fee allocations reconcile exactly to the configured PHP fee among ordering members.
6. No member can access another member's lifetime spending total.
7. No unverified listing can enter automated cart processing.
8. No cart automation path can invoke checkout or payment.
9. A partial automation failure does not erase successful item results or cause blind duplicate additions.
10. Stale catalog data is always distinguishable from current data.

Suggested operational metrics: time to prepare an order, number of manual spreadsheet edits avoided, count of price/stock discrepancies found during Finalizing, cart transfer success rate, and number of duplicate/variant errors. Baselines and target thresholds remain TBD.

## 14. Risks and assumptions

| Risk / assumption | Impact | Required treatment |
|---|---|---|
| Hareruya terms may prohibit scraping/reuse | Could block catalog release | Legal/terms review before production scraping |
| Public-listing extraction may be unreliable or inaccurate | Wrong price/stock/variant | Validate extraction, timestamps, stale fallback, manual review |
| Hareruya may change page structure or rate limits | Catalog/agent breakage | Monitoring, bounded retries, graceful failure |
| Variant identity may be ambiguous | Wrong card added | Exact-match rules; block ambiguous automation |
| Hareruya login/session behavior unknown | Agent may not authenticate reliably | Feasibility spike; manual login fallback |
| Hareruya login/session behavior unknown | Cart automation interruption | Use dedicated browser recovery and manual login; never store credentials in cloud |
| Cart may clear on browser close | Duplicate/missing items | Inspect live cart before resume |
| Actual FX rate may be entered incorrectly | Incorrect PHP invoice | Restrict entry to Admin after charge; validate positive rate and audit entry/corrections |
| Email provider/hosting not within free tiers | Deployment blocked | Keep Vercel, Railway, Supabase, and Gmail usage within free-tier constraints; do not provision paid plans |
| Optional receipt storage unspecified | Sensitive purchase evidence exposed | Store only a minimal optional reference or controlled upload if free-tier limits permit |
| Archived batch detail expires after three months | Historical batch detail unavailable | Preserve aggregate confirmed lifetime spending and audit/correction records |
| Frankfurter estimate may be unavailable | Misleading dashboard estimate | Use 0.400 PHP per JPY fallback and label it as fallback |

## 15. Remaining open questions requiring product-owner decisions

The core use case and the following decisions have been resolved by interview:
- 8–10 private users; Google Sign-In plus server-side allowlist.
- One active batch; Open → Finalizing → Purchased, with Admin-only transitions.
- ¥20,000 is a visible red warning, not a hard limit.
- Public extraction scope is limited to card name, language, condition, price, stock, and listing URL.
- Catalog identity is the exact listing URL plus language and condition; card name is display metadata and is not a merge key.
- Direct HTTP requests may view publicly available Hareruya pages, but no login, CAPTCHA, or access-control bypass is permitted.
- Japan postage is allocated proportionally; local fee is fixed/configurable and allocated equally.
- A free Frankfurter JPY-to-PHP estimate is used for estimates; the Admin enters the actual PHP charge rate after checkout.
- If Frankfurter is unavailable, estimates use 0.400 PHP per JPY.
- The actual PHP-per-JPY rate is calculated by dividing the locally charged PHP amount by the grand JPY batch total.
- Purchase notification is sent once, after paid confirmation, with estimated PHP and all fulfillment flags.
- Orange items require Admin decision; Yellow items require Admin quantity/fulfillment decision.
- Red items are not added and remain marked OOS.
- Partial items remain visible and require user confirmation before inclusion in a later batch.
- The MVP 3 agent is locally operated, manually launched, and cannot checkout or pay.
- The Super Admin may add/remove Admins; Admins may manage regular users.
- The paid-batch email is sent from the Super Admin's Gmail account; failed email is not retried.
- Batches remain in the archive for three months.
- Lifetime spending changes only at purchase confirmation or an audited purchase correction.
- The system and all integrations operate within free-tier limits.

Remaining implementation details requiring technical approval:

1. **Google OAuth/session setup:** Which OAuth library/session strategy is used for the existing Admin Google account.
2. **Gmail sending setup:** Which Gmail API/OAuth method sends summaries without a paid provider.
3. **Agent transport:** Polling versus WebSocket and the exact credential revocation mechanism.
4. **Supported desktop/browser:** Minimum OS and Playwright browser versions.
5. **Cart evidence details:** How the agent records name, quantity, and total evidence shown by Hareruya.
6. **Archive purge implementation:** Exact scheduled purge mechanics after three months while preserving lifetime totals.

## 16. Implementation authorization

The owner has approved implementation of this PRD and the companion technical specification. Implementation should proceed in roadmap order and within the agreed free-tier constraints.

The following remain implementation details rather than blockers:
- Google OAuth/session implementation and Gmail sending setup.
- Agent transport, desktop/browser support, and cart-evidence handling.
- Archive-purge implementation after three months.

Paid hosting, database, email, or service plans remain out of scope unless explicitly approved later.
