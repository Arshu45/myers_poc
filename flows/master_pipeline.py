"""
flows/master_pipeline.py
========================
Standalone Master Flow orchestrator.
Discovers target configs, runs them concurrently as tasks, and executes enrichment.

Usage:
    prefect server start (in background)
    python flows/master_pipeline.py
"""

import sys
import os
from prefect import flow, task, get_run_logger

# Ensure project root is in system path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.run_standalone import load_targets, scrape_single_target
from enrichment.enricher import enrich_promotions


@task(name="Scrape Brand Target", retries=1, retry_delay_seconds=15)
def scrape_brand_target(target: dict) -> dict:
    """
    Scrapes ONE brand target.
    Runs concurrently inside Prefect's thread pool.
    """
    logger = get_run_logger()
    logger.info("[%s] Starting concurrent extraction task...", target.get("brand", "?"))
    try:
        return scrape_single_target(target)
    except Exception as e:
        logger.error("[%s] Scraping task failed: %s", target.get("brand", "?"), e)
        return {"brand": target.get("brand", "unknown"), "error": str(e)}


@task(name="Enrich Data")
def enrich_all(batch_size: int = 200) -> dict:
    """Runs GLiNER AI model to classify extracted promotions."""
    logger = get_run_logger()
    logger.info("Starting GLiNER enrichment pass on new promotions...")
    summary = enrich_promotions(batch_size=batch_size)
    return summary


@task(name="Generate Summary Report")
def generate_report(results: list[dict], enrichment_summary: dict):
    """Logs the final summary checklist to the console."""
    logger = get_run_logger()

    report_lines = [
        "",
        "╔══════════════════════════════════════════════╗",
        "║         PROMO SCRAPER - RUN SUMMARY          ║",
        "╠══════════════════════════════════════════════╣",
        f"║  💡 Enriched    : {enrichment_summary.get('enriched', 0):<27}║",
        "╠══════════════════════════════════════════════╣",
        "║  BRAND SCRAPING CONCURRENCY CHECKLIST        ║",
        "╠══════════════════════════════════════════════╣",
    ]
    for r in results:
        brand = r.get("brand", "Unknown")
        if "error" in r:
            report_lines.append(f"║  ❌ {brand:<14} | ERROR: {r['error'][:23]:<24} ║")
        else:
            offers = r.get("offers_extracted", 0)
            stored = r.get("offers_stored", 0)
            cost = r.get("estimated_cost_usd", 0.0)
            report_lines.append(
                f"║  ✓ {brand:<14} | Offers: {offers:<3} | Stored: {stored:<3} | Cost: ${cost:<4} ║"
            )
    report_lines.append("╚══════════════════════════════════════════════╝")
    logger.info("\n".join(report_lines))


@flow(name="Standalone Promo Scraper Pipeline", log_prints=True)
def master_pipeline(enrich_batch_size: int = 50):
    """
    1. Loads all target JSON configuration cards.
    2. Maps and scrapes all targets in parallel.
    3. Runs GLiNER enrichment downstream.
    4. Outputs final run metrics.
    """
    logger = get_run_logger()
    logger.info("🚀 Standalone Master Pipeline starting...")

    # Load targets
    targets = load_targets()
    if not targets:
        logger.error("No brand targets configured under config/targets/!")
        return

    # Run scraping concurrent tasks
    logger.info("Submitting %d target configurations concurrently...", len(targets))
    hybrid_futures = scrape_brand_target.map(targets)

    # Run enrichment downstream after scraping completes
    enrichment_summary = enrich_all(
        enrich_batch_size,
        wait_for=hybrid_futures
    )

    # Gather results and generate report
    results = [f.result() for f in hybrid_futures]
    generate_report(results, enrichment_summary)


if __name__ == "__main__":
    master_pipeline()
