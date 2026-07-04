# Myers — Competitor Promotional Intelligence Platform

---

## System Architecture Overview

```mermaid
graph TB
    subgraph Orchestration["⚙️ Orchestration Layer (Prefect)"]
        SCHED["🕐 Daily Scheduler\n6:00 AM AEST"]
        FLOW["Master Pipeline Flow"]
        SCHED --> FLOW
    end

    subgraph Scraping["🌐 Concurrent Scraping Engine"]
        FLOW --> T1["Brand Task 1\nDavid Jones"]
        FLOW --> T2["Brand Task 2\nMyers Competitor A"]
        FLOW --> T3["Brand Task 3\nMyers Competitor B"]
        FLOW --> TN["Brand Task N\n... 85 sites total"]
    end

    subgraph Extraction["🔍 Hybrid Extraction Engine (per site)"]
        PW["Playwright\nStealth Browser"]
        TEXT["Text Strategy\nCSS Selector Scraping"]
        VISION["Vision Strategy\nGemini AI on Screenshots"]
        HIDDEN["Hidden Image\nIn-Browser Fetch"]
        PW --> TEXT
        PW --> VISION
        PW --> HIDDEN
    end

    subgraph Enrichment["🧠 AI Enrichment Layer"]
        GLINER["GLiNER NLP Model\nCategory Classification"]
        GEMINI["Gemini 2.5 Flash\nVisual Banner Extraction"]
    end

    subgraph Storage["🗄️ PostgreSQL Database"]
        COMP["competitors"]
        PROMO["promotions"]
        RUN["scraping_runs"]
    end

    subgraph Monitoring["📊 Monitoring & Alerts"]
        ALERT["Zero-Result Alerting"]
        DASH["Health Dashboard"]
        LOG["Structured Logging"]
    end

    T1 & T2 & T3 & TN --> PW
    TEXT --> GLINER
    VISION --> GEMINI
    HIDDEN --> GEMINI
    GEMINI --> GLINER
    GLINER --> Storage
    Storage --> Monitoring
```

---

## Data Flow — End to End

```mermaid
flowchart LR
    A["📅 Scheduler\nTriggers Daily"] --> B["Load config/targets/\n*.json files"]
    B --> C{"Submit all brands\nas parallel tasks"}

    C --> D1["site_1.json"]
    C --> D2["site_2.json"]
    C --> DN["site_n.json"]

    D1 & D2 & DN --> E["Playwright\nLaunches stealth browser"]

    E --> F{"Page\nloaded?"}
    F -- Yes --> G["Run text selectors\nExtract visible promo text"]
    F -- No / Timeout --> FAIL["Log failure\nTrigger alert"]

    G --> H{"Any text\noffers found?"}
    H -- Yes --> I["Filter by promo regex\ndeduplicate by content hash"]
    H -- No --> J["Run screenshot selectors\nCapture visible banners"]

    J --> K{"Any image\nelements found?"}
    K -- Yes --> L["Screenshot visible\nelements"]
    K -- Partial/Hidden --> M["Fetch image bytes\nvia in-browser JS fetch"]

    L & M --> N["Send to Gemini 2.5 Flash\nExtract offers from image"]
    N --> I

    I --> O["Build offer items\nwith brand, title, discount %"]
    O --> P["GLiNER NLP\nClassify category"]
    P --> Q["Upsert to PostgreSQL\nwith offer_hash deduplication"]
    Q --> R["Update scraping_run\nrecord with stats"]
    R --> S["Generate Summary\nReport in Prefect logs"]
```

---

## Per-Site Scraping Decision Logic

```mermaid
flowchart TD
    START["New Site Target\nloaded from JSON"] --> LAUNCH["Launch Playwright\nwith Stealth Profile"]
    LAUNCH --> GOTO["page.goto(url)\nwait_until=domcontentloaded"]
    GOTO --> TIMEOUT{"Navigation\nTimeout?"}
    TIMEOUT -- Yes --> RETRY["Retry once\nwith 5s delay"]
    RETRY --> FAIL["Mark site as FAILED\nSend alert"]
    TIMEOUT -- No --> SCROLL["Scroll page\nto trigger lazy loads"]
    SCROLL --> BACK["Scroll back to top"]

    BACK --> TEXTSTRAT{"strategy =\ntext or hybrid?"}
    TEXTSTRAT -- Yes --> TXTSEL["Query all\ntext_selectors"]
    TXTSEL --> FILTER["Filter: length > 8,\nmatches promo regex,\nnot duplicate"]
    FILTER --> TEXTOFFERS["Text offers collected"]

    BACK --> IMGSTRAT{"strategy =\nscreenshot or hybrid?"}
    IMGSTRAT -- Yes --> IMGSEL["Query all\nscreenshot_selectors"]
    IMGSEL --> ELEM["For each element"]
    ELEM --> ISIMG{"Is IMG\ntag?"}

    ISIMG -- No --> BBOX{"Bounding box\n>= 100x50px?"}
    BBOX -- Yes --> SSELEM["Screenshot\nelement"]
    BBOX -- No --> SKIP["Skip element"]

    ISIMG -- Yes --> VISIBLE{"Visible in\nviewport?"}
    VISIBLE -- Yes --> SSELEM
    VISIBLE -- No/Hidden --> FETCH["Fetch image bytes\nvia JS fetch() API"]
    FETCH --> DEDUP

    SSELEM --> DEDUP{"MD5 hash\nduplicate?"}
    DEDUP -- Duplicate --> SKIP
    DEDUP -- Unique --> DIMCHECK{"Width/Height/Aspect\nratio above threshold?"}
    DIMCHECK -- Fail --> SKIP
    DIMCHECK -- Pass --> GEMINI["Send to Gemini Vision\nExtract promotional offers"]
    GEMINI --> IMGOFFERS["Image offers collected"]

    TEXTOFFERS & IMGOFFERS --> MERGE["Merge & deduplicate\nall offers"]
    MERGE --> DB["Save to PostgreSQL"]
```

---

## Database Schema

```mermaid
erDiagram
    competitors {
        int id PK
        string name
        string website_url
        bool enabled
        datetime created_at
    }

    promotions {
        int id PK
        int competitor_id FK
        string offer_title
        string raw_text
        string source_name
        string source_url
        string category
        float discount_min
        float discount_max
        float extraction_confidence
        string offer_hash
        datetime scraped_at
        datetime created_at
        bool is_enriched
    }

    scraping_runs {
        int id PK
        string spider_name
        string prefect_run_id
        datetime started_at
        datetime finished_at
        string status
        int items_scraped
        int items_inserted
        int items_updated
    }

    scraping_sources {
        int id PK
        string spider_name
        string source_url
        bool enabled
    }

    competitors ||--o{ promotions : "has many"
```

---

## Project Timeline (Gantt)

```mermaid
gantt
    title Myers Competitor Intelligence Platform — Delivery Timeline
    dateFormat  YYYY-MM-DD
    section Phase 1 - Infrastructure
    Core scraping engine           :p1a, 2026-07-07, 7d
    PostgreSQL schema & models     :p1b, 2026-07-07, 5d
    Prefect pipeline skeleton      :p1c, 2026-07-10, 5d
    Config registry system         :p1d, 2026-07-13, 3d
    Gemini Vision integration      :p1e, 2026-07-14, 4d
    GLiNER enrichment pipeline     :p1f, 2026-07-16, 4d
    Phase 1 Review & Sign-off      :milestone, 2026-07-21, 0d

    section Phase 2 - Site Batch 1 (30 sites)
    Site analysis & classification :p2a, 2026-07-22, 5d
    Low complexity sites (10)      :p2b, 2026-07-22, 7d
    Medium complexity sites (12)   :p2c, 2026-07-27, 10d
    High complexity sites (8)      :p2d, 2026-08-01, 12d
    Batch 1 QA & validation        :p2e, 2026-08-10, 4d
    Phase 2 Review & Sign-off      :milestone, 2026-08-14, 0d

    section Phase 3 - Site Batch 2 (55 sites)
    Low complexity sites (15)      :p3a, 2026-08-17, 8d
    Medium complexity sites (27)   :p3b, 2026-08-19, 18d
    High complexity sites (13)     :p3c, 2026-08-25, 20d
    Batch 2 QA & validation        :p3e, 2026-09-10, 5d
    Phase 3 Review & Sign-off      :milestone, 2026-09-15, 0d

    section Phase 4 - Monitoring & Hardening
    Zero-result alerting           :p4a, 2026-09-16, 4d
    Proxy pool integration         :p4b, 2026-09-16, 5d
    Retry logic & circuit breakers :p4c, 2026-09-18, 4d
    Health dashboard               :p4d, 2026-09-22, 5d
    Load & concurrency testing     :p4e, 2026-09-24, 4d
    Phase 4 Review & Sign-off      :milestone, 2026-09-30, 0d

    section Phase 5 - UAT & Handover
    Client UAT period              :p5a, 2026-10-01, 10d
    Bug fixes & tuning             :p5b, 2026-10-05, 7d
    Documentation & runbook        :p5c, 2026-10-08, 5d
    Final handover                 :milestone, 2026-10-15, 0d
```

---

## Phase 1 — Core Infrastructure (Weeks 1–2)

### Goal

Stand up the complete scraping engine so any single site can be scraped end-to-end before we scale to 85 sites.

### Tasks

| # | Task | Owner | Days | Acceptance Criteria |
| --- | --- | --- | --- | --- |
| 1.1 | Playwright stealth browser setup (anti-bot headers, JS injection) | Backend Eng | 2 | Page loads on David Jones without CAPTCHA |
| 1.2 | Hybrid extraction engine (text + screenshot + hidden-image fetch) | Backend Eng | 3 | All 3 strategies fire correctly on a test site |
| 1.3 | PostgreSQL schema — competitors, promotions, scraping_runs | Backend Eng | 2 | Migrations run cleanly; upsert deduplicates by `offer_hash` |
| 1.4 | Config registry — `config/targets/*.json` auto-discovery | Backend Eng | 1 | Adding a JSON file auto-includes it in the run |
| 1.5 | Gemini Vision API integration with retry/backoff | Backend Eng | 2 | Image banner correctly returns structured offers |
| 1.6 | GLiNER category enrichment pipeline | Backend Eng | 2 | "Take an extra 50% off" → category = "Clothing" |
| 1.7 | Prefect flow — concurrent `.map()` per brand | Backend Eng | 2 | 3 test sites run in parallel, not sequentially |
| 1.8 | Unit tests for core engine components | Backend Eng | 2 | Offer hash, dedup logic, regex filter covered |

### Deliverable

A running pipeline that scrapes **3 pilot sites** (David Jones, The Iconic, Forever New) concurrently and stores results in PostgreSQL.

---

## Phase 2 — Site Batch 1: First 30 Sites (Weeks 3–7)

### Goal

Integrate and validate the first 30 competitor sites provided by Myers.

### Site Classification Process

```mermaid
flowchart LR
    SITE["New Site\nReceived"] --> INSPECT["Manual DevTools\nInspection (30 min)"]
    INSPECT --> BOT{"Bot Protection\nDetected?"}
    BOT -- None --> LOW["Tier: LOW\nEst: 0.5-1 day"]
    BOT -- Cloudflare / Basic --> MED["Tier: MEDIUM\nEst: 1-2 days"]
    BOT -- Akamai / DataDome --> HIGH["Tier: HIGH\nEst: 3-5 days"]
    BOT -- Login / Geo Wall --> VHIGH["Tier: VERY HIGH\nEst: 5-8 days\nFlag to client"]

    LOW & MED & HIGH & VHIGH --> CONFIG["Write JSON config\ntest_selectors, screenshot_selectors"]
    CONFIG --> TEST["Run extractor\nVerify DB output"]
    TEST --> QA["QA sign-off\nMin 3 valid offers extracted"]
```

### Tasks

| # | Task | Days |
| --- | --- | --- |
| 2.1 | Classify all 30 sites into complexity tiers | 3 |
| 2.2 | Integrate low-complexity sites (≈10 sites) | 7 |
| 2.3 | Integrate medium-complexity sites (≈12 sites) | 12 |
| 2.4 | Integrate high-complexity sites (≈8 sites) | 18 |
| 2.5 | QA each site — validate ≥3 offers in DB | 4 |
| 2.6 | Client data sample review | 1 |

### Acceptance Criteria

- All 30 sites extract at least 3 valid promotional offers per daily run
- Data visible in PostgreSQL with correct competitor linkage
- Zero unhandled exceptions in Prefect logs

---

## Phase 3 — Site Batch 2: Remaining 55 Sites (Weeks 8–15)

### Goal

Complete integrations for all remaining sites.

### Tasks

| # | Task | Days |
| --- | --- | --- |
| 3.1 | Classify remaining 55 sites | 4 |
| 3.2 | Integrate low-complexity sites (≈15 sites) | 10 |
| 3.3 | Integrate medium-complexity sites (≈27 sites) | 30 |
| 3.4 | Integrate high-complexity sites (≈13 sites) | 35 |
| 3.5 | QA all sites, regression test Batch 1 | 5 |
| 3.6 | Performance test — all 85 sites run concurrently | 2 |

> [!NOTE]
Any sites that are technically unscrapable (e.g. full Akamai challenge with no workaround) will be formally flagged to Myers with a written explanation. Alternative data acquisition options (e.g. public API, commercial data provider) will be proposed.
> 

---

## Phase 4 — Monitoring, Hardening & Proxy (Weeks 16–18)

### Goal

Make the system production-resilient before handover.

### Monitoring Architecture

```mermaid
flowchart TB
    RUN["Daily Pipeline Run\nCompletes"] --> CHECK{"Any site returned\n0 offers?"}
    CHECK -- No --> OK["✅ All healthy\nLog success"]
    CHECK -- Yes --> ALERT["🔔 Send Alert\nSlack / Email"]
    ALERT --> WHO["Notify:\n- Dev team\n- Optional: Myers dashboard"]
    WHO --> ACTION{"Is site\ncritical?"}
    ACTION -- Yes --> FIX["Priority fix\nwithin 24h SLA"]
    ACTION -- No --> LOG2["Log to maintenance\nqueue for next sprint"]
```

### Tasks

| # | Task | Days |
| --- | --- | --- |
| 4.1 | Zero-result detection + Slack/email alerting | 3 |
| 4.2 | Proxy pool integration (BrightData / Oxylabs) | 4 |
| 4.3 | Exponential backoff + circuit breaker per site | 3 |
| 4.4 | Prefect scheduling (daily at 6 AM AEST) | 1 |
| 4.5 | Health dashboard (simple ops view) | 4 |
| 4.6 | Concurrency + load testing (all 85 sites parallel) | 3 |
| 4.7 | DB indexing + query optimisation | 2 |

---

## Phase 5 — UAT & Handover (Weeks 19–20)

### Tasks

| # | Task | Days |
| --- | --- | --- |
| 5.1 | Client UAT environment setup | 1 |
| 5.2 | UAT period — Myers team validates data quality | 10 |
| 5.3 | Bug fixes from UAT feedback | 5 |
| 5.4 | Runbook — how to add a new site, rerun a failed site | 2 |
| 5.5 | Admin guide — config file format reference | 1 |
| 5.6 | Code handover + repository access | 1 |
| 5.7 | Final sign-off | 1 |

### Handover Package

- ✅ Source code repository (Git)
- ✅ `config/targets/*.json` — one file per site, documented
- ✅ Database migration scripts
- ✅ Runbook: daily operations & incident response
- ✅ Admin guide: how to add a new competitor site
- ✅ Architecture diagram (this document)

---

## Technology Stack

| Layer | Technology | Rationale |
| --- | --- | --- |
| Browser Automation | **Playwright** (Python) | Handles JS-heavy sites; supports stealth mode |
| AI Vision | **Gemini 2.5 Flash** | Best cost/quality for promotional banner extraction |
| NLP Enrichment | **GLiNER** (local model) | Fast, free, runs locally — no per-call cost |
| Orchestration | **Prefect** | Concurrent task mapping, retries, scheduling, UI |
| Database | **PostgreSQL** | Production-grade, handles concurrent writes from parallel tasks |
| Proxy Layer | **BrightData / Oxylabs** | Rotating residential IPs for anti-bot bypass |
| Configuration | **JSON files** (`config/targets/`) | Non-engineers can update site selectors without code changes |
| Language | **Python 3.12** | Ecosystem alignment with Playwright, Prefect, GLiNER |

---

## Risk Register

| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| Site redesign breaks selectors | High | Medium | 0-result alerting; monthly maintenance budget |
| Anti-bot blocks scraper completely | Medium | Medium | Proxy rotation; stealth fingerprinting; escalate to client |
| Gemini API outage / rate limits | Low | Low | Retry with backoff; local fallback to text-only |
| Scope creep: more sites added mid-project | Medium | Medium | Define site batches in contract; price additions separately |
| PostgreSQL write contention at 85 concurrent tasks | Low | Medium | Per-task isolated sessions; connection pool (SQLAlchemy) |
| Legal challenge from a retailer | Low | High | Audit ToS; respect robots.txt; rate limit requests |

---

## Definition of Done

A site integration is **complete** when:

1. ✅ JSON config file exists in `config/targets/<brand_name>.json`
2. ✅ At least **3 valid promotional offers** are extracted and stored in PostgreSQL
3. ✅ The site runs successfully in the **concurrent Prefect pipeline** without errors
4. ✅ Extracted data has been **reviewed and approved** by QA
5. ✅ The `scraping_runs` table shows `status = success` for the site
6. ✅ A zero-result **alert fires correctly** when the site is intentionally broken in a test

---

*Document prepared for Myers engagement. Subject to revision based on client feedback.*