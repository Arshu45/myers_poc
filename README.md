# Promo Scraper Platform

A standalone, production-grade promotional scraper platform. Extracts, enriches, and stores competitor promotional data using Playwright browser emulation, Gemini Vision AI, GLiNER NER, and Prefect orchestration.

---

## Project Structure

```
promo-scraper-platform/
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
├── config/
│   └── targets/
│       ├── david_jones.json
│       ├── forever_new.json
│       └── the_iconic.json
├── database/
│   ├── __init__.py
│   ├── connection.py
│   └── models.py
├── enrichment/
│   ├── __init__.py
│   ├── enricher.py
│   ├── gliner_extractor.py
│   └── llm_extractor.py
├── extractor/
│   ├── __init__.py
│   └── hybrid_extractor.py
├── flows/
│   └── master_pipeline.py
└── scripts/
    └── run_standalone.py
```

---

## Setup

### 1. Initialize Virtual Environment

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Install Playwright Browser Engine

```bash
playwright install chromium
```

### 3. Configure Environment

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

---

## Running

### Sequential CLI (for local debugging/testing)

```bash
python scripts/run_standalone.py
```

### Concurrent Orchestrated Pipeline (Prefect)

Start the Prefect server first (optional, for UI):

```bash
prefect server start
```

Then run the master pipeline:

```bash
python flows/master_pipeline.py
```

---

## Architecture

| Layer | Technology | Role |
|---|---|---|
| **Scraping** | Playwright (Chromium) | Browser emulation, screenshot capture |
| **Vision AI** | Gemini API | Promotional banner extraction from screenshots |
| **NER Enrichment** | GLiNER (local model) | Zero-shot classification of offer categories |
| **LLM Fallback** | Groq API | Structured attribute parsing when GLiNER confidence is low |
| **Storage** | PostgreSQL + SQLAlchemy | Persisting competitor promotions |
| **Orchestration** | Prefect | Concurrent task scheduling, retries, observability |
