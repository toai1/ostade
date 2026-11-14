# Ostade — online launch readiness

Prepared so the network can go live **after** the bar association (Ordre des
avocats) approves it. Nothing here deploys Ostade; it lists what is ready, what
is left, and who has to decide each item.

Status legend: **[done]** in this repository and verified locally ·
**[yours]** needs your decision or an account · **[bar]** needs the bar's
agreement · **[todo]** code work I can do next.

---

## 1. What "supervised by the bar" adds

Supervision is not just a logo. It changes four things:

| Requirement | What it means in Ostade |
|---|---|
| Members are real lawyers | Every lawyer is checked against the roll (tableau) before posting. Self-declared bar numbers are not proof. |
| Professional secrecy | Case files, messages and assistant inputs must not leave the machine/host you control, and non-members must never see another lawyer's data. |
| Personal-data law | Algeria's Law 18-07 requires a declaration to ANPDP, a stated purpose, retention limits, and a way to export/delete an account. |
| Accountability | The bar needs an audit trail of who approved which member, and who did what with member data. |

---

## 2. Decisions only you and the bar can make

| # | Decision | Why it blocks launch | Suggested default |
|---|---|---|---|
| 1 | Who is the data controller — you, or the bar? | Determines the privacy notice, the ANPDP declaration and who answers complaints. | The bar is controller; Ostade is the processor, under a written agreement. |
| 2 | Where is it hosted? | Residency and confidentiality expectations; a bar may require hosting in Algeria or with a named provider. | One VPS or colocated server in Algeria, dedicated to this app, encrypted disk. |
| 3 | Who can sign up? | Open signup vs invitation-only is a policy decision. | Invitation or approval-only for the pilot (`REGISTRATION_OPEN=false` after invitations). |
| 4 | Is membership free, paid, or bar-funded? | Decides whether billing is needed at all in phase 1. | Free during the pilot; billing behind a flag. |
| 5 | Domain + TLS certificate | Cookies/tokens over plain HTTP are unusable in production. | `ostade.<bar-domain>.dz`, Let's Encrypt or the bar's certificate. |
| 6 | Who approves members, and how often? | The verification queue needs a named owner. | A bar staff account listed in `ADMIN_EMAILS`, reviewed weekly. |
| 7 | Retention periods | Legal requirement to state them. | Posts/messages: life of the account. Case files: as long as the lawyer's account. Backups: 30 days. |

---

## 3. Phase 1 — security foundation **[done in source]**

Verified locally against a second instance running in production mode:

- **Signing secret is enforced.** Production refuses to start with a missing,
  documented, or short `SECRET_KEY` (`backend/app/core/config.py`). Old builds
  shipped `mizan-desktop-local-secret-key-2026`, which let anyone mint a token
  for any account — I confirmed `owner` was reachable that way before the fix.
- **No wildcard CORS.** Origins come from `PUBLIC_ORIGIN` / `ALLOWED_ORIGINS`;
  empty means cross-origin is refused (`backend/main.py`).
- **Credential endpoints are rate limited** per IP with `Retry-After`
  (`backend/app/core/security.py`), so login cannot be sprayed and signup cannot
  be mass-created.
- **Security headers** on every response, HSTS when the public origin is HTTPS.
- **No more `user.id == 1` superuser.** Admin rights come from `ADMIN_EMAILS`;
  billing confirmation uses the admin key or `ADMIN_EMAILS`
  (`agent.py`, `billing.py`).
- **Binding is loopback by default.** The desktop app no longer listens on the
  LAN unless `BIND_HOST` is set explicitly.
- **File paths are contained.** `..\..\data.db`-style names are rejected and
  uploads are stripped to a bare filename (`files.py`).

Still **[todo]** in phase 1, before public traffic:

- Per-user storage roots for `/api/files` (the FileManager library is already
  per-user; the conversion pipeline still shares one directory).
- Stream uploads to disk instead of reading them into RAM (2 GB plans today).
- Token revocation: logout is client-side only, so a stolen token lives 7 days.
- Replace `create_all` + ad-hoc `ALTER TABLE` with Alembic migrations.

---

## 4. Phase 2 — accounts, verification, recovery

**[done]** Registration (lawyer/guest), login, 7-day trial, role gates, and the
bar verification workflow end to end: a lawyer submits a bar number and card at
`/verification`, an administrator works the queue (`/api/verification/admin/queue`),
and approval sets the badge and expiry. The legacy `/api/admin/verifications`
queue remains for older clients.

**[todo]**
1. Email verification on signup, and password reset. Needs a transactional
   email sender — the repo already uses Resend in the legacy `server/`, so keep
   that provider and add `RESEND_API_KEY`, `MAIL_FROM`.
2. Optional TOTP two-factor for lawyers (bar numbers are public, accounts are
   valuable).
3. Account export and deletion (Law 18-07), with a grace period.
4. Email delivery of verification decisions; today the decision is stored and the
   outbox records the notification, but delivery needs SMTP.

Turn it on with `VERIFY_LAWYERS=true` only once the queue has an owner, or
nobody can post.

---

## 5. Phase 3 — billing

The manual flow is first-class: the member requests a plan, pays by CIB /
Edahabia / PayPal quoting a reference, an administrator confirms (`billing.py`).
That is enough for a supervised pilot, and it already handles the Algerian
reality that direct debits and cards are uneven.

**[done]** Invoices with sequential numbering, line items, optional VAT, due
dates, print view and manual payment records; optional Chargily hosted checkout
on the billing page and in the client portal, with an HMAC-verified webhook as
the only source of truth for a payment. Without `CHARGILY_SECRET` the checkout is
hidden and the manual flow is used. See [PRACTICE.md](PRACTICE.md).

**[yours]** To turn on automatic payments:
- **Chargily Pay** — set `CHARGILY_SECRET`, `CHARGILY_WEBHOOK_SECRET`, and
  `CHARGILY_MODE=live` after the merchant account is approved.
- **SATIM / CIB e-payment** — needs a merchant agreement with a bank; slower to
  obtain, better fees and settlement for a bar.

**[todo]** refunds, dunning and receipts email. Keep the manual path as fallback:
it is what a bar is most likely to accept first.

---

## 6. Phase 4 — personal data and confidentiality

- Data minimisation: bar number, jurisdiction, and profile are enough; do not
  add national ID scans.
- Encryption at rest for the host disk, and encrypted backups.
- **Audit trail is persisted.** Practice actions (matter changes, document
  access, invoice state, signature events, verification decisions, checkout)
  are recorded in `audit_events` with actor, IP and metadata; admins read it at
  `/api/admin/audit`. Notifications are recorded in `notification_outbox` so a
  configured sender can deliver them later without losing the event.
- Privacy notice + terms approved by the bar, linked from registration.
- ANPDP declaration before public launch.
- The installable web app caches only its interface shell, never API responses;
  case data is not left in the browser cache when the tab closes.
- Incident procedure: who is notified, within what delay, and how sessions are
  invalidated (rotate `SECRET_KEY`).
- **Ostade data leaves the device only when the member opts in.** By default the
  assistant uses the bundled local model. A member can enter their own API key
  (OpenAI, Gemini, Claude, Grok, Mistral, OpenRouter, …) from the Ostade
  settings panel; the key is stored per account in `agent_settings` and the
  question plus retrieved context are then sent to that provider. Warn members
  in the privacy notice and never set a server-wide `AGENT_*_API_KEY` for a
  provider you are not prepared to send client documents to.
- **Keys at rest.** Per-member keys in `agent_settings.keys_json` are encrypted
  only by disk encryption today. Encrypt the column (or move the secret to a
  KMS/secret store) before a public launch, and restrict database backups.

---

## 7. Phase 5 — operations

| Item | Target |
|---|---|
| TLS | nginx/Caddy in front, HTTP redirected, HSTS (see `deploy/nginx.conf`) |
| Process | `uvicorn` behind the proxy, `ENVIRONMENT=production`, restarts supervised |
| Database | SQLite is fine for a few dozen lawyers; move to Postgres (`DATABASE_URL`) before hundreds |
| Backups | Nightly database + uploads, off-host, **restore tested quarterly** |
| Monitoring | uptime check on `/health`, disk space alert, error log review |
| Logs | no tokens, passwords, or document text; keep 30 days |
| Capacity | the local model needs ~3 GB RAM per concurrent assistant user; size accordingly or disable Ostade on the shared host |

---

## 8. Phase 6 — deployment

Artifacts in `deploy/`: `nginx.conf`, `docker-compose.prod.yml`,
`env.production.example`. Recommended path:

1. Build the frontend export (`cd frontend && npm run build`), copy `out/` to the
   host, set `FRONTEND_DIR` to it (server mode does not serve a UI otherwise).
2. Build the backend image or run the PyInstaller binary as a service.
3. Start Postgres (or keep SQLite for the pilot) and mount `UPLOAD_DIR` /
   `PROCESSED_DIR` on persistent storage.
4. Put nginx in front with TLS; set `TRUST_PROXY_HEADERS=true`.
5. Set every variable in `env.production.example`; generate `SECRET_KEY` with
   `python -c "import secrets; print(secrets.token_urlsafe(48))"`.
6. Run the acceptance matrix below, then invite the pilot group.

---

## 9. Acceptance matrix (run before inviting anyone)

| # | Check | Expected |
|---|---|---|
| 1 | Start with a default `SECRET_KEY` in production | Process refuses to start |
| 2 | Forged token signed with any documented secret | 401 |
| 3 | `OPTIONS` from a foreign origin | No `Access-Control-Allow-Origin` |
| 4 | 13 rapid logins from one IP | 429 with `Retry-After` |
| 5 | Register a lawyer with `VERIFY_LAWYERS=true` | 200, `is_verified: false` |
| 6 | That lawyer posts before approval | 403 "still being verified" |
| 7 | Admin approves, lawyer posts again | 200 |
| 8 | Guest posts / opens the schedule | 403 |
| 9 | `DELETE /api/files/delete/..\..\data.db` | 400, file untouched |
| 10 | Signup with `REGISTRATION_OPEN=false` | 403 |
| 11 | Two accounts cannot read each other's files or calendar | 404/empty |
| 12 | Backup restored on a clean host | Login + files intact |
| 13 | Open `/portal?t=...` without a session | Only shared documents, events, invoices and signatures; no internal notes |
| 14 | Review from the portal vs. a random account | Portal review is `is_verified`, random one is not |
| 15 | Change signed content after creating a signature request | Signing returns 409 and asks for a new link |
| 16 | Start checkout with `CHARGILY_SECRET` unset | No online button; manual CIB/Edahabia/PayPal flow offered |
| 17 | Install the web app, go offline, reload | `/offline/` appears; `/api/*` is never served from the cache |

---

## 10. Suggested sequence

1. **Now → bar conversation:** phase 1 items above, privacy notice draft, ANPDP
   paperwork, hosting decision. Nothing public.
2. **Pilot (invited lawyers only):** `REGISTRATION_OPEN=false`,
   `VERIFY_LAWYERS=true`, manual billing, 20–50 members, weekly review.
3. **Public launch:** email verification + reset, automated billing if the bar
   wants it, Postgres, monitoring, and the full acceptance matrix on the real
   domain.

Realistic effort: phase 1 remainder + phase 2 email flows ≈ 3–4 working days of
code; phase 3 charging ≈ 2–3 days plus bank/business onboarding; phases 4–5 are
mostly process and paperwork owned by you and the bar.
