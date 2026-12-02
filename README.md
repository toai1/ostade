# Ostade — the legal operating system for Algeria 

Ostade is a private practice platform for lawyers: a lawyers-only network, a
matter-centric practice manager, a client portal, invoices, e-signature and
verified bar profiles. It runs as a web app, an installable PWA, and a desktop
application that also bundles a full file-conversion toolkit (Arabic OCR,
scanning, image enhancement, PDF/video/audio conversion).

The conversion engine (formerly ConvertX Arabic) is still here; the product is
now built around legal practice first.

## Desktop app (Ostade)

The Electron desktop app bundles the backend, frontend, llama.cpp and an
optional offline model. Installers are built natively per platform:

| Platform | Architectures | Installer |
|----------|---------------|-----------|
| Windows | x64 | Inno Setup `.exe` (with model) or portable `.zip` |
| macOS | x64, arm64 | `.dmg` and `.zip` |
| Linux | x64, arm64 | `.AppImage` and `.deb` |

Windows on ARM is not supported yet because OpenCV and PyMuPDF have no
`win_arm64` wheels; the x64 build runs under emulation.

The on-device model is never loaded at startup. Fast mode is the default: no
model in memory, answers come from the law base and the saved web cache. The
**Fast / AI on** switch in Ostade loads the model on demand and it is unloaded
after two minutes of inactivity or immediately when fast mode is turned back on,
so leaving Ostade running does not pin 2-3 GB of RAM or all CPU cores. See
[docs/BUILD_CROSS_PLATFORM.md#performance-and-resource-use](docs/BUILD_CROSS_PLATFORM.md#performance-and-resource-use).

The bundled weights are presented in the app as **Ostade Core 4B** (the model
file keeps its upstream `qwen3-4b` name so existing installs keep working).
Members can also point Ostade at a model server on their own computer — Ollama,
LM Studio, llama.cpp, vLLM, Jan or KoboldCpp — from **AI provider → Local
software**. The app probes the server's `/models` endpoint and fills the model
list, so no exact model id has to be guessed. Only loopback and private-network
addresses are probed.

To use a hosted model, open **AI provider**, choose a cloud provider, enter its
model and API key, then save. Choosing a cloud provider enables online answers;
the current question, necessary context for a short follow-up, and relevant
retrieved excerpts are sent to that provider. Ostade does not forward the whole
chat transcript. Review the provider's privacy terms before including
confidential client information. API keys are stored by the backend and are
never included in answers. If the provider is unavailable, Ostade keeps the
grounded source-only answer and shows why the model could not respond. The
default remains local/offline operation.

Ostade is offline-first but not offline-only. When a question is not covered by
the curated Algerian-law base, it looks up public sources (DuckDuckGo and
Wikipedia) and labels them as web sources. Successful lookups are saved to
`data/ostade_web_cache.json` (30-day TTL, 400 entries) next to the database —
`%APPDATA%\Ostade\data` in the desktop app — so repeated and follow-up questions
are answered instantly, and stale results are reused when the network is down.

Build instructions, signing/notarization and the CI matrix are in
[docs/BUILD_CROSS_PLATFORM.md](docs/BUILD_CROSS_PLATFORM.md). For a Windows
quick start see [BUILD_DESKTOP.md](BUILD_DESKTOP.md).

### User manual and USB bundle

The illustrated user manual is generated from the app palette and copy:

```bash
python scripts/make_user_manual.py            # manual/Ostade-User-Manual.pptx + .pdf + .html
python scripts/make_source_zip.py             # clean source archive
python scripts/make_usb_bundle.py --drive D:  # START-HERE, manual, source, installers
```

`scripts/make_user_manual.py` needs `python-pptx` and `reportlab` in the build
environment: `pip install python-pptx reportlab`. They are build helpers and not
runtime dependencies. Pass `--no-pdf` to skip the PDF on a machine without
ReportLab.
The USB bundle refuses to overwrite an existing folder unless `--force` is
given, and it writes a `SHA256SUMS.txt` for every copied file.

## Practice platform

Beyond the network, Ostade is a practice-management layer built around the
**matter**: the client, documents, hearings, deadlines, invoices, signatures,
notes and the client portal all hang from the same file.

- **Matters** — reference, category, status, court, case number, opposing party,
  documents, deadlines and an internal timeline. Conflict check before opening.
- **Clients & intake** — a public, rate-limited intake form per lawyer; the client
  follows the request with a private token, and the lawyer accepts it into a
  matter in one step.
- **Client portal** — a revocable token link where the client sees shared
  documents, upcoming hearings, invoices, documents to sign and a timeline.
- **Invoices** — sequential numbers, line items, tax, due dates, print view,
  manual CIB/Edahabia/PayPal with a reference, and optional Chargily checkout.
- **E-signature** — draw-to-sign with a SHA-256 content hash and a certificate
  (name, time, IP, user agent, hash). Explicitly a *simple* electronic signature,
  not a qualified one.
- **Firms & roles** — owner/admin/lawyer/paralegal/assistant, invite codes,
  email invitations, member management and shared firm matters.
- **Verified reviews** — a review is verified only when it is tied to a real
  matter through the client portal; the lawyer can reply publicly.
- **Search, audit and notifications** — one scoped search across matters,
  documents, invoices, intakes and colleagues; an audit trail for practice
  actions; and a notification outbox that sends by SMTP/WhatsApp when configured
  and stays queued when not.
- **Bar verification** — submit a bar number and card, human review queue,
  verified badge, expiry tracking.
- **Installable web app** — manifest, icons, a cached shell and an `/offline/`
  page. API responses are never cached.

The full architecture, endpoints, configuration and pre-pilot checklist are in
[docs/PRACTICE.md](docs/PRACTICE.md).

## Features

### Core Features
- ✅ **PDF Tools**: Merge, split, compress, convert, OCR
- ✅ **Document Scanner**: Auto edge detection, perspective correction (like CamScanner)
- ✅ **Image Enhancement**: Auto-enhance, brightness, contrast, denoise, sharpen
- ✅ **Multi-Language OCR**: Arabic, English, French, Russian, Chinese, Spanish + 30+ languages
- ✅ **Image Converter**: JPG, PNG, WebP, TIFF, GIF, HEIC, RAW, etc.
- ✅ **Document Converter**: Word, Excel, PowerPoint to PDF
- ✅ **Video/Audio Converter**: FFmpeg-powered conversions
- ✅ **Batch Processing**: Process 100+ files at once

### Unique Features
- ✅ Arabic OCR with high accuracy (fine-tuned Tesseract)
- ✅ Multi-language OCR in single document
- ✅ Document scanner with enhancement
- ✅ Workflow chains (multi-step processing)
- ✅ Client-side processing option
- ✅ API for developers

### Country-aware assistant
- ✅ Answers under the law of the country saved on your profile (chosen at registration)
- ✅ A country named in the question always wins ("divorce in France" is answered under French law)
- ✅ Algeria has the curated legal base; every other country is answered from live web sources, clearly labelled, and never from invented statutes
- ✅ Guest accounts default to Algeria until they choose a country
- ✅ Links and long text pasted into the chat (or into deep research) are fetched and read first, not replaced by a generic web search
- ✅ The latest pasted sources and uploaded documents are remembered per member, so a follow-up ("summarise these sources") still works after the transcript is trimmed

### Payment Methods
- **International**: Visa, Mastercard, PayPal
- **Algeria**: Edhabia, CCP, CIB (via Chargily Pay)

## Tech Stack

- **Frontend**: Next.js 14, React, Tailwind CSS
- **Backend**: Python FastAPI
- **Database**: PostgreSQL
- **Queue**: Redis
- **OCR**: Tesseract (with Arabic support)
- **Image Processing**: OpenCV
- **PDF**: Stirling-PDF, PyPDF2
- **Deployment**: Docker, Docker Compose

## Quick Start

### Prerequisites
- Docker and Docker Compose
- 4GB RAM minimum
- 20GB disk space

### 1. Clone and Setup
```bash
cd convertx-arabic
cp backend/.env.example backend/.env
```

### 2. Configure Environment
Edit `backend/.env` with your settings:
```env
SECRET_KEY=your-secret-key-here
STRIPE_API_KEY=sk_test_xxx
PAYPAL_CLIENT_ID=xxx
CHARGILY_API_KEY=xxx
```

### 3. Run with Docker
```bash
cd docker
docker-compose up -d
```

### 4. Access the Application
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## Project Structure

```
convertx-arabic/
├── backend/               # Python FastAPI backend
│   ├── app/
│   │   ├── api/          # API routes
│   │   ├── models/       # Database models
│   │   └── core/         # Core config & DB
│   ├── main.py           # Entry point
│   ├── requirements.txt  # Python dependencies
│   └── Dockerfile
│
├── frontend/             # Next.js frontend
│   ├── app/             # Next.js pages
│   ├── components/      # React components
│   ├── package.json
│   └── Dockerfile
│
├── docker/              # Docker configuration
│   ├── docker-compose.yml
│   └── README.md
│
└── README.md
```

## API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/token` - Login
- `GET /api/auth/me` - Get current user

### PDF Tools
- `POST /api/conversions/pdf/merge` - Merge PDFs
- `POST /api/conversions/pdf/split` - Split PDF
- `POST /api/conversions/pdf/compress` - Compress PDF
- `POST /api/conversions/pdf/to-word` - PDF to Word
- `POST /api/conversions/pdf/to-images` - PDF to Images
- `POST /api/conversions/images/to-pdf` - Images to PDF

### Document Scanner
- `POST /api/scanner/detect-edges` - Auto-detect document edges
- `POST /api/scanner/scan` - Scan and enhance document
- `POST /api/scanner/perspective-transform` - Manual perspective fix

### Image Enhancement
- `POST /api/enhancement/auto-enhance` - Auto magic enhance
- `POST /api/enhancement/brightness-contrast` - Adjust B&C
- `POST /api/enhancement/denoise` - Remove noise
- `POST /api/enhancement/sharpen` - Sharpen image
- `POST /api/enhancement/grayscale` - Convert to grayscale
- `POST /api/enhancement/bw-threshold` - Black & white
- `POST /api/enhancement/deskew` - Straighten rotated image
- `POST /api/enhancement/rotate` - Rotate image
- `POST /api/enhancement/remove-shadows` - Remove shadows

### OCR
- `POST /api/ocr/extract-text` - Extract text from image/PDF
- `POST /api/ocr/extract-text-json` - Multi-language extraction
- `POST /api/ocr/ocr-pdf` - Create searchable PDF with OCR
- `GET /api/ocr/languages` - Get supported languages

### Payments
- `GET /api/payments/plans` - Get available plans
- `GET /api/payments/subscription` - Get current subscription
- `POST /api/payments/stripe/create-checkout` - Create Stripe checkout
- `POST /api/payments/paypal/create-order` - Create PayPal order
- `POST /api/payments/chargily/create-payment` - Create Chargily payment

### Practice (matters, clients, billing, signatures)
- `GET/POST /api/matters` and `/api/matters/{id}` - Matter files, notes, documents, deadlines
- `POST /api/clients/intake`, `GET /api/clients/intake/{token}` - Public intake and status
- `GET /api/clients/portal/{token}` - Client portal (token only, no session)
- `GET/POST /api/invoices`, `/api/invoices/{id}/print` - Invoices and print view
- `POST /api/invoices/public/{token}/{id}/checkout` - Optional online invoice payment
- `GET/POST /api/signatures` and `/api/signatures/public/{token}/sign` - E-signature
- `GET/POST /api/firms` - Firm, team, roles, invite codes
- `GET/POST /api/reviews/lawyer/{username}` - Verified reviews and replies
- `GET /api/search?q=...` - Scoped search across the practice
- `GET/POST /api/verification/*` - Bar verification and admin queue
- `GET /api/billing/plans`, `POST /api/billing/checkout` - Plans and hosted checkout

`GET /api/meta` lists every loaded module and tag. The interactive schema is at
`/docs` when the API is running.

## Supported Languages (OCR)

| Language | Code | Status |
|----------|------|--------|
| Arabic | ara | ✅ Fine-tuned |
| English | eng | ✅ Best |
| French | fra | ✅ Good |
| Russian | rus | ✅ Good |
| Chinese (Simplified) | chi_sim | ✅ Good |
| Chinese (Traditional) | chi_tra | ✅ Good |
| Spanish | spa | ✅ Good |
| German | deu | ✅ Good |
| + 80+ more | | ✅ |

## Pricing Plans

Prices are in Algerian dinars. Every new account gets a 7-day Pro trial.

| Plan | Price | Daily conversions | File size | OCR/month |
|------|-------|-------------------|-----------|-----------|
| Free | 0 DZD | 5 | 10 MB | 10 |
| Pro | 2,000 DZD/mo | Unlimited | 2 GB | Unlimited |
| Enterprise | 5,000 DZD/mo | Unlimited | 15 GB | Unlimited |

The manual CIB / Edahabia / PayPal flow works with no payment provider. When
`CHARGILY_SECRET` is set, the billing page and the client portal also offer an
online card checkout.

## Development

### Running Locally (Without Docker)

**Backend:**
```bash
cd backend
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your settings
uvicorn main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

## License

MIT License - Feel free to use for personal and commercial projects.

## Support

For issues and questions, please open a GitHub issue or contact support@convertx.com