# Ostade practice layer

Ostade is not a social network with a file converter bolted on. The **matter** is
the spine: a client, a case number, a court, documents, hearings, invoices,
signatures, notes and a private client portal all hang from it. Every module in
this document writes back to the same audit trail, so a firm can answer "who did
what, to which file, and when" without exporting anything.

This document covers the practice layer added on top of the original network:
matters, clients and intake, the client portal, invoices and online checkout,
e-signature, firms and roles, verified reviews, search, bar verification, the
notification outbox, the audit log, and the installable web app.

---

## 1. The matter as the spine

```
Client ──< Intake request ──> Matter ──< Document
                                 ├──< CaseEvent (hearings, filings)
                                 ├──< Note / timeline entry
                                 ├──< Invoice ──< Payment
                                 ├──< SignatureRequest
                                 ├──< Deadline
                                 └──  Portal token (client-facing, read-only)
```

A matter is visible to:

- its **owner**;
- active members of the **firm** that owns it (role-scoped);
- the **client**, through a portal token only, never through the API session.

`Matter.portal_token` is random and revocable by disabling the portal. Portal
responses are intentionally narrow: shared documents, scheduled events, invoices,
pending signatures and a timeline. Internal notes and conflict checks never cross
that boundary.

### Data model

All practice tables live in `backend/app/models/legal.py`:

`Firm`, `FirmMember`, `Matter`, `MatterNote`, `MatterDocument`, `MatterDeadline`,
`ClientIntake`, `Invoice`, `InvoicePayment`, `SignatureRequest`, `LawyerReview`,
`BarVerification`, `NotificationOutbox`, `AuditEvent`.

The schema is additive. `Base.metadata.create_all` creates the new tables on an
existing database; the only ad-hoc migration is `case_events.matter_id`, which is
added when missing so old calendars keep working.

---

## 2. Roles and permissions

| Firm role | Read firm matters | Write matters/documents | Manage members | Firm settings |
|---|---|---|---|---|
| `owner` | yes | yes | yes | yes |
| `admin` | yes | yes | yes | yes |
| `lawyer` | yes | yes | no | no |
| `paralegal` | yes | add material / read | no | no |
| `assistant` | yes | add material / read | no | no |

Guests never see firm matters. A lawyer outside the firm sees nothing unless the
matter is explicitly shared. Administrative actions (verification decisions,
billing confirmation, outbox dispatch) are restricted to `ADMIN_EMAILS` or the
`BILLING_ADMIN_KEY`.

---

## 3. Modules

### 3.1 Matters

- Create from a client, an accepted intake, or from scratch.
- Reference, category, status, priority, court, case number, opposing party,
  opened date and description.
- Documents are stored below `UPLOAD_DIR/matters/<matter_id>/`; original
  filenames are preserved for download but sanitised on disk.
- Notes and deadlines build the internal timeline. Deadlines also feed the
  dashboard summary.
- Conflict check: search existing matters and clients for the same name before
  opening a new file.

Endpoints: `/api/matters`, `/api/matters/{id}`, notes, documents, deadlines,
timeline, conflicts.

### 3.2 Clients and intake

- `POST /api/clients/intake` is public: a prospective client submits a request
  from `/intake?l=<lawyer>`.
- Rate limited per IP. The request receives its own random token; the client can
  follow the status at `/intake?t=<token>` without an account.
- The lawyer sees the request in `/clients`, can add a note, accept it (which
  creates a matter) or decline it.
- Accepting an intake can open the portal immediately.

### 3.3 Client portal

Public, token-only, no session:

- `GET /api/clients/portal/{token}`
- `GET /api/clients/portal/{token}/documents/{id}/download`
- `POST /api/clients/portal/{token}/review`

The portal shows the matter summary, shared documents, upcoming hearings, invoices
(with payment state), pending signatures, a timeline, and a review form once the
matter is closed. A review submitted this way is **verified** because it is tied
to a real matter.

### 3.4 Invoices

- Sequential numbers (`INV-YYYY-XXXXXXXX`), line items, optional tax, due date,
  notes.
- Statuses: `draft`, `sent`, `paid`, `void`.
- Print view is server-rendered HTML at `/api/invoices/{id}/print` (auth) or
  `/api/invoices/public/{portal_token}/{id}/print` (client).
- Manual payment is first-class: bank transfer, CIB, Edahabia or PayPal with a
  reference recorded against the invoice.
- Online checkout is optional. When `CHARGILY_SECRET` is set, the client portal
  and the billing page can open a hosted checkout. The webhook is the only place
  a payment is trusted; it is verified with `CHARGILY_WEBHOOK_SECRET`.

### 3.5 E-signature

- `POST /api/signatures` creates a request from a title, body, optional document,
  and a signer.
- The content hash is SHA-256 over title + body + signer + the document bytes.
- The signer opens `/sign?t=<token>`, draws a signature, types their legal name
  and consents. The certificate records name, time, IP, user agent and the hash.
- Declining records a reason and notifies the lawyer.
- This is a **simple electronic signature with an audit trail**, not a qualified
  electronic signature. The UI says so on the signing page and certificate. A
  qualified provider (e.g. a national trust service) can be added later without
  changing the matter model.

### 3.6 Firms and team

- Create a firm, join with an invite code, invite by email, change roles, remove
  members, rotate the invite code, edit firm details.
- A firm owns matters; members access them according to their role.
- The firm page also shows member count, open matters and outstanding invoices.

Endpoints: `/api/firms`, `/api/firms/mine`, `/api/firms/join`,
`/api/firms/{id}/invite`, `/api/firms/{id}/members/{member_id}`,
`/api/firms/{id}/invite-code`.

### 3.7 Verified reviews

- Public aggregate at `GET /api/reviews/lawyer/{username}`.
- `POST /api/reviews/lawyer/{username}` upserts the current user's review.
- A review is marked verified when the reviewer is the client on one of the
  lawyer's matters (by `client_user_id` or email match).
- The lawyer can reply once per review; replies are shown publicly.
- The profile page shows the average, verified count, list and reply controls.

### 3.8 Search

One authenticated endpoint, scoped to what the caller may see:

`GET /api/search?q=...` returns grouped `lawyers`, `posts`, `matters`,
`documents`, `invoices` and `intakes`. The `/search` page renders each group with
links back to the owning page. Static export uses query parameters, never dynamic
routes.

### 3.9 Bar verification

- A lawyer submits a bar number, association, optional expiry and a card or
  certificate (image or PDF).
- Administrators review the queue, approve or reject with a note, and can download
  the card.
- Verified lawyers get the badge and can post when `VERIFY_LAWYERS=true`.
- Verification is still a human check against the roll; Ostade does not claim to
  replace the bar's own register.

Endpoints: `/api/verification/me`, `/submit`, `/admin/queue`, `/admin/{id}`,
`/{id}/card`.

### 3.10 Audit and notifications

- `AuditEvent` records actor, action, entity, entity id, IP and metadata for
  practice actions (matter changes, invoice state, verification decisions,
  checkout, portal access).
- `NotificationOutbox` records every notification that should leave the system.
  If SMTP or WhatsApp Cloud API is configured it is sent; otherwise it stays
  queued with a reason so nothing is silently lost.
- Admin views: `/api/admin/audit`, `/api/admin/notifications`,
  `POST /api/admin/notifications/dispatch`.

---

## 4. Configuration

Practice features work with no configuration. These settings unlock the external
paths; every one is optional.

| Variable | Effect |
|---|---|
| `WEB_BASE_URL` | Base URL used in portal and signature links. |
| `PORTAL_LINK_TTL_DAYS` | How long a portal link stays valid (default 365). |
| `SIGNATURE_LINK_TTL_DAYS` | Signature link lifetime (default 30). |
| `INVOICE_DUE_DAYS` | Default invoice due date (default 30). |
| `INVOICE_TAX_RATE` | Default tax rate (default 0). |
| `BILLING_CIB_ACCOUNT`, `BILLING_EDAHABIA_ACCOUNT`, `BILLING_PAYPAL_EMAIL`, `BILLING_SUPPORT_EMAIL` | Manual payment instructions shown to members and clients. |
| `CHARGILY_SECRET`, `CHARGILY_WEBHOOK_SECRET`, `CHARGILY_MODE` | Enable hosted checkout; `test` or `live`. |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_TLS` | Send notification outbox emails. |
| `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_ID` | Send WhatsApp Cloud API notifications. |
| `VERIFY_LAWYERS` | Require bar verification before posting. |

Without Chargily, checkout is hidden and the UI keeps the manual CIB/Edahabia/
PayPal flow. Without SMTP/WhatsApp, notifications stay in the outbox and are
visible to administrators.

---

## 5. Static export and the installable web app

The frontend is a static Next.js export (`output: 'export'`). There are no
dynamic `[id]` routes, so every detail view uses a query parameter:

| Page | Parameters |
|---|---|
| `/matters` | `?m=<matter id>`, `?new=1`, `?client=<name>` |
| `/clients` | `?intake=<id>` |
| `/invoices` | `?i=<invoice id>` |
| `/signatures` | `?s=<signature id>` |
| `/intake` | `?l=<lawyer username>` or `?t=<intake token>` |
| `/portal` | `?t=<portal token>`, `?paid=1` |
| `/sign` | `?t=<signature token>` |
| `/lawyers` | `?u=<username>` |
| `/firm` | `?join=<invite code>` |
| `/search` | `?q=<query>` |

### PWA

`public/manifest.webmanifest`, `public/icon-*.png`, `public/sw.js`,
`app/offline/page.jsx` and `components/PwaRegister.jsx` make the web app
installable and give it an offline shell.

- The service worker is registered only in production and is skipped inside the
  desktop shell (`window.mizan` / `window.convertx`), which already has its own
  offline runtime and local API.
- API responses are **never** cached. If the network is down, case data fails
  normally and the UI shows its own error. Only the interface shell, static
  assets and `/offline/` are cached.
- Navigation requests try the network first, then the cache, then `/offline/`.

---

## 6. Operating notes

- **Migrations.** New tables are created by `create_all`. Existing databases get
  `case_events.matter_id` added at startup. Move to Alembic before the schema
  changes stop being additive.
- **Backups.** The database and `UPLOAD_DIR` must be backed up together; a
  matter without its files is worse than no matter at all. Restore-test quarterly.
- **Storage.** Uploads are streamed to disk by the practice API. Keep
  `UPLOAD_DIR` on encrypted storage, and restrict it to the service account.
- **Secrets.** `backend/.env` and `server/.env` are not part of the clean source
  copy or the installers. Rotate `SECRET_KEY`, `CHARGILY_WEBHOOK_SECRET` and
  `BILLING_ADMIN_KEY` before launch.
- **Signature limits.** Say "simple electronic signature" everywhere. Do not
  advertise it as qualified, and do not use it where the law requires a qualified
  signature until a qualified provider is integrated.
- **Payment limits.** Chargily's minimum charge is 75 DZD. The checkout helper
  raises smaller amounts to that floor. The webhook, not the browser, activates a
  plan or marks an invoice paid.

---

## 7. Verification checklist (practice)

Run these on a clean database before a pilot:

1. Register a lawyer, create a firm, invite a colleague, join with the code.
2. Create a matter; confirm a non-member cannot read it.
3. Upload a document, share it with the client, download it from the portal.
4. Add a hearing and a deadline; check the dashboard and schedule.
5. Create an invoice, send it, pay it manually, print it.
6. Create a portal token; open `/portal?t=...` in a private window.
7. Create a signature request, sign at `/sign?t=...`, download the certificate.
8. Accept an intake and confirm the matter, client and portal are linked.
9. Run `/api/search` for the client name and the matter reference.
10. Close the matter, submit a verified review from the portal, check the
    lawyer profile shows it as verified.
11. Submit a bar verification, approve it as an admin, confirm the badge.
12. Check `/api/admin/audit` and the notification outbox contain the events.
13. Install the web app from the browser, go offline, reload: `/offline/` should
    appear and no API response should be served from cache.
