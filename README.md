# ❄️ WarmConnect – A Winter Help Network

A clean, modular, beginner-friendly **Winter Hacks / Bharat Build Tour** hackathon project that connects people who need winter essentials (blankets, jackets, sweaters, woollen socks, shawls, and more) with community donors willing to share them.

> **Current Storage Mode:** This version runs **100% locally using JSON files** (`data/requests.json`, `data/donations.json`, and `data/matches.json`). **AWS is NOT connected**, no cloud resources are created, and no paid services are required.
>
> **Demo Data Notice:** Pre-loaded sample entries labeled *(Demo)* or `DEMO` are **fictional placeholder records** included for hackathon demonstration.

---

## 1. The Problem

Every winter, shelters, outdoor workers, students, and families need warm essentials like blankets, jackets, and sweaters. At the same time, households and college groups often have clean, unused winter clothing. Without simple coordination, donations go to the wrong locality, items get double-promised, and requests remain untracked.

## 2. Our Solution

**WarmConnect** is a winter-themed web platform built with Python and Streamlit that:
1. Collects validated **requests** for winter essentials.
2. Collects validated **donations** with live quantity tracking (`Total`, `Allocated`, `Available`).
3. Runs a transparent **Smart Matching Engine** matching by **item type + locality**, supporting **partial matching**, and **preventing duplicate allocation**.
4. Tracks every request visually with **progress bars** and clear statuses: **Pending → Partially Matched → Matched → Fulfilled**.
5. Gives organizers an **Admin Dashboard** with charts, search/filters, CSV export, status updates, safe record cleanup, and demo-data reset.

---

## 3. Features

- **Home Dashboard** — Purpose overview, KPI cards with plain-language subtext, a clear **Understanding Request Statuses** guide, status bar chart, unit totals summary, recent requests with progress bars, and working quick action buttons.
- **Request Winter Essentials** — Consistent form that preserves your inputs if validation fails (and clears cleanly on success), optional instant auto-matching, and a **What Happens Next** confirmation box showing matched partner IDs and remaining quantities.
- **Donate Winter Essentials** — Matching donor form with validation, auto-matching confirmation showing which requests received items and how many units stay available, and allocation progress bars on every donation card.
- **Smart Matching & Request Tracking** — Live preview table showing `Allocate`, `Req Left After`, `Donor Left After`, and `Result` (`Full`/`Partial`); one-click **Run Smart Matching** with a plain-English result summary; idempotent re-runs that never duplicate allocations; filterable request tracking with inline status explanations and expandable allocation details; and a full allocation history log.
- **Admin Dashboard** — KPI cards (including fulfillment rate %), donation stock & request status charts, searchable/filterable Requests & Donations tables with **CSV export**, request status updater, matching runner, safe deletion of unmatched test records, and confirmation-gated demo data reset.

### Request Status Definitions

| Status | Meaning |
| :--- | :--- |
| **Pending** | No donations matched yet (0%). Waiting for a matching item in the same locality. |
| **Partially Matched** | Some units are allocated, but more units are still needed. |
| **Matched** | 100% of requested units are allocated and ready for physical handover. |
| **Fulfilled** | Items have been handed over and marked complete by the admin. |

---

## 4. Technology Stack

| Layer | Technology |
| :--- | :--- |
| Frontend & App Server | Python + [Streamlit](https://streamlit.io/) |
| Charts & Tables | Pandas + Streamlit native charts |
| Active Storage (This Version) | **Local JSON files** (thread-safe atomic writes in `data/`) |
| Configuration | Environment variables (`config.py`, optional `.env`) |
| Testing | `pytest` + Streamlit `AppTest` |
| Cloud Adapter (Future Scope) | Optional `boto3` Amazon DynamoDB module included in codebase (inactive by default) |

---

## 5. Architecture & Folder Structure

```text
warmconnect/
├── app.py                          # Main Streamlit entry point & synced navigation
├── config.py                       # Settings, item list, localities, status labels
├── requirements.txt                # Python dependencies
├── .env.example                    # Environment variable template (no secrets)
├── .gitignore                      # Ignores .env, credentials, venv, cache
├── README.md                       # Project documentation & demo script
├── AWS_BILLING_SAFETY.md           # Student billing & security checklist (for future AWS use)
├── storage/
│   ├── __init__.py                 # Backend factory (defaults to local JSON)
│   ├── base.py                     # Abstract StorageBackend interface
│   ├── json_storage.py             # Active local JSON storage backend
│   └── dynamodb_storage.py         # Optional future AWS DynamoDB adapter (not connected)
├── services/
│   ├── __init__.py
│   ├── models.py                   # Validation, ID generation, status helpers
│   ├── matching_service.py         # Smart matching, partial & duplicate-safe allocation
│   └── demo_data.py                # Fictional demo dataset reset helper
├── components/
│   ├── __init__.py
│   ├── theme.py                    # Winter CSS theme, hero, progress bar & alert styles
│   ├── cards.py                    # KPI cards, status badges, progress-bar record cards
│   ├── home_page.py                # Home dashboard & status guide
│   ├── request_page.py             # Request form, confirmation & request list
│   ├── donate_page.py              # Donation form, confirmation & donation list
│   ├── matching_page.py            # Matching preview, runner, tracking & history
│   └── admin_page.py               # Admin stats, filters, exports & management
├── data/
│   ├── requests.json               # Pre-loaded fictional demo requests
│   ├── donations.json              # Pre-loaded fictional demo donations
│   └── matches.json                # Pre-loaded fictional demo matches
├── scripts/
│   └── create_dynamodb_tables.py   # Optional manual helper for future AWS setup (dry run default)
└── tests/
    ├── __init__.py
    ├── test_models.py              # Validation & status unit tests
    ├── test_storage.py             # JSON persistence, fallback & mocked adapter tests
    └── test_matching.py            # Matching, partial & anti-duplicate-allocation tests
```

---

## 6. Run Locally in VS Code (Windows)

```powershell
# 1. Open the project folder
cd C:\Users\sudeep\.gemini\antigravity\scratch\warmconnect

# 2. Create & activate virtual environment (first time only)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run automated tests
pytest -v

# 5. Launch WarmConnect
streamlit run app.py
```

Open `http://localhost:8501` in your browser. The badge at the top will clearly show:
> **Local JSON Storage (No AWS Required)**

---

## 7. 2–3 Minute Hackathon Demonstration Script

1. **Introduction (20s):**
   *"Hi everyone! This is **WarmConnect – A Winter Help Network**. It connects people who need blankets, jackets, and sweaters with local donors, using a simple digital platform that runs completely locally on JSON storage."*
2. **Home Dashboard (25s):**
   Show the KPI cards, the **Understanding Request Statuses** guide (**Pending**, **Partially Matched**, **Matched**, **Fulfilled**), the status chart, and click a **Quick Action** button to prove smooth navigation.
3. **Smart Matching Demo (45s):**
   Open **Smart Matching**. Show the preview table displaying exact quantities **before and after** matching:
   - `REQ-DEMO-102` (Lajpat Nagar, Jackets) → allocated **3** from `DON-DEMO-205` (becomes **Matched**, leaving **1** jacket available).
   - `REQ-DEMO-103` (Rohini, Sweaters) → allocated **7** from `DON-DEMO-204` (becomes **Partially Matched**, **5** still needed).
   Click **Run Smart Matching** and read the plain-English result summary. Click **Run Smart Matching** a **second time** to show zero duplicate allocations!
4. **Live Form & Tracking Demo (40s):**
   Go to **Donate Essentials**, submit **4 Shawls** in **Dwarka** with auto-match enabled. Show the **What Happens Next** confirmation box linking directly to `REQ-DEMO-105`. Then view its updated **progress bar** under **Smart Matching → Track Requests**.
5. **Admin Dashboard & Future Scope (30s):**
   Open **Admin Dashboard**, show the charts, filter/CSV export buttons, update a request status to **Fulfilled**, and explain that our clean `StorageBackend` interface keeps data local in JSON today while allowing optional **Amazon DynamoDB** integration as future scope.

---

## 8. Future Scope (Including Optional AWS Integration)

WarmConnect is **not connected to AWS** in this version. The codebase is intentionally structured so cloud features can be added later when ready:

- **Amazon DynamoDB Integration (Future Scope):** A modular `DynamoDBStorage` adapter (`storage/dynamodb_storage.py`) using `boto3` and a manual table setup script (`scripts/create_dynamodb_tables.py`, dry-run by default) are included as scaffolding. Before ever connecting AWS, review [`AWS_BILLING_SAFETY.md`](AWS_BILLING_SAFETY.md) to check account plan, credits, DynamoDB pricing, and budget alerts.
- **Nearby Locality Matching:** Match adjacent neighbourhoods using pincodes or geographic distance when exact locality stock is empty.
- **Urgency & Priority Ranking:** Prioritize night shelters, elderly care, and children during severe cold waves.
- **Authentication & Role-Based Access:** Protect the Admin Dashboard with user login before public deployment.
- **Notifications:** Notify donors and requesters when a match occurs or handover is scheduled.
- **Volunteer Pickup Tracking:** Assign volunteers and record delivery confirmations.

---

## 9. Disclosure of AI Coding Tools

This project was developed with assistance from an AI coding assistant to scaffold and refine the modular Python structure, Streamlit UI styling, matching logic, automated tests, and documentation. All code, tests, and local JSON workflows are transparent and designed for a beginner student to understand, modify, and explain clearly during the hackathon demo.
