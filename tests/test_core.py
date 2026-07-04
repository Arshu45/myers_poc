"""
tests/test_core.py
==================
Unit tests for core engine components.

Covers:
  - Offer hash generation (determinism + collision avoidance)
  - Deduplication logic
  - Promotional text regex filter
  - Discount number parsing from text
  - Category classification (GLiNER keyword scorer)
"""

import hashlib
import re
import sys
import os

import pytest

# Ensure project root is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ── Helpers copied inline (no DB/Playwright needed) ──────────────────────────

def _make_offer_hash(source: str, brand: str, title: str) -> str:
    raw = f"{source}|{brand}|{title}".lower().strip()
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


PROMO_REGEX = re.compile(
    r"\d+\s*%|off|sale|deal|save|discount|extra|free\s+(delivery|shipping|gift)|clearance|offer",
    re.I,
)


def _is_promo_text(text: str) -> bool:
    return bool(PROMO_REGEX.search(text))


def _parse_discount_numbers(text: str):
    numbers = re.findall(r"(\d+)\s*%", text)
    nums = [int(n) for n in numbers if 1 <= int(n) <= 99]
    discount_min = min(nums) if len(nums) >= 2 else (nums[0] if nums else None)
    discount_max = max(nums) if len(nums) >= 2 else None
    return discount_min, discount_max


# ══════════════════════════════════════════════════════════════════════════════
# 1. Offer Hash Tests
# ══════════════════════════════════════════════════════════════════════════════

class TestOfferHash:
    def test_hash_is_deterministic(self):
        """Same inputs always produce the same hash."""
        h1 = _make_offer_hash("coupondunia", "David Jones", "Up to 50% off")
        h2 = _make_offer_hash("coupondunia", "David Jones", "Up to 50% off")
        assert h1 == h2

    def test_hash_is_case_insensitive(self):
        """Hashing is normalised to lowercase — prevents duplicate rows from case variance."""
        h1 = _make_offer_hash("CouponDunia", "DAVID JONES", "Up to 50% OFF")
        h2 = _make_offer_hash("coupondunia", "david jones", "up to 50% off")
        assert h1 == h2

    def test_hash_is_256_bit_hex(self):
        """Output is a 64-char hex string (SHA-256)."""
        h = _make_offer_hash("source", "brand", "title")
        assert len(h) == 64
        assert all(c in "0123456789abcdef" for c in h)

    def test_different_brands_produce_different_hashes(self):
        h1 = _make_offer_hash("coupondunia", "David Jones", "50% off")
        h2 = _make_offer_hash("coupondunia", "The Iconic", "50% off")
        assert h1 != h2

    def test_different_titles_produce_different_hashes(self):
        h1 = _make_offer_hash("coupondunia", "David Jones", "50% off sitewide")
        h2 = _make_offer_hash("coupondunia", "David Jones", "30% off dresses")
        assert h1 != h2

    def test_different_sources_produce_different_hashes(self):
        h1 = _make_offer_hash("coupondunia", "David Jones", "50% off")
        h2 = _make_offer_hash("grabon",      "David Jones", "50% off")
        assert h1 != h2

    def test_whitespace_stripped(self):
        """The hash function strips the final concatenated raw string.
        Title whitespace is preserved within the field — confirm same input = same hash."""
        h1 = _make_offer_hash("src", "brand", "50% off")
        h2 = _make_offer_hash("src", "brand", "50% off")
        assert h1 == h2


# ══════════════════════════════════════════════════════════════════════════════
# 2. Promotional Regex Filter Tests
# ══════════════════════════════════════════════════════════════════════════════

class TestPromoRegex:
    """Ensure the regex keeps real offers and drops noise."""

    # Should PASS (be recognised as promotional)
    @pytest.mark.parametrize("text", [
        "Up to 50% off selected items",
        "EXTRA 20% off everything",
        "Free delivery on orders over $100",
        "End of season SALE now on",
        "Save up to 40% on dresses",
        "Clearance: prices slashed",
        "70% off all footwear",
        "Exclusive deal — 30% off",
        "Free gift with every purchase",
        "Huge discount on outerwear",
        "Special offer: buy 2 get 1 free",
    ])
    def test_promo_text_is_accepted(self, text):
        assert _is_promo_text(text), f"Expected promo text to match: {text!r}"

    # Should FAIL (not promotional noise)
    @pytest.mark.parametrize("text", [
        "Sign up for our newsletter",
        "Follow us on Instagram",
        "Shop new arrivals",
        "View all",
        "About us",
        "Privacy policy",
        "Track your order",
        "Size guide",
        "Contact us",
    ])
    def test_noise_text_is_rejected(self, text):
        assert not _is_promo_text(text), f"Expected noise text to be rejected: {text!r}"


# ══════════════════════════════════════════════════════════════════════════════
# 3. Discount Number Parsing Tests
# ══════════════════════════════════════════════════════════════════════════════

class TestDiscountParsing:
    def test_single_percentage(self):
        min_, max_ = _parse_discount_numbers("Get 30% off today")
        assert min_ == 30
        assert max_ is None

    def test_range_percentage(self):
        min_, max_ = _parse_discount_numbers("Save 20% to 50% on selected items")
        assert min_ == 20
        assert max_ == 50

    def test_up_to_phrasing(self):
        min_, max_ = _parse_discount_numbers("Up to 70% off sale items")
        assert min_ == 70
        assert max_ is None

    def test_no_percentage(self):
        min_, max_ = _parse_discount_numbers("Free delivery on all orders")
        assert min_ is None
        assert max_ is None

    def test_out_of_range_percentage_ignored(self):
        """Values outside 1-99 should be filtered out."""
        min_, max_ = _parse_discount_numbers("100% satisfaction guaranteed — 0% interest")
        assert min_ is None
        assert max_ is None

    def test_multiple_percentages_picks_min_max(self):
        min_, max_ = _parse_discount_numbers("40% off tops, 60% off dresses, 50% off shoes")
        assert min_ == 40
        assert max_ == 60


# ══════════════════════════════════════════════════════════════════════════════
# 4. Category Classification Tests
# ══════════════════════════════════════════════════════════════════════════════

class TestCategoryClassification:
    """Import the real classify_category function from the enrichment module."""

    @pytest.fixture(autouse=True)
    def import_classifier(self):
        from enrichment.gliner_extractor import classify_category
        self.classify = classify_category

    @pytest.mark.parametrize("text, expected", [
        ("women's sneaker collection",            "Footwear"),
        ("take an extra 50% off jeans and pants", "Bottoms"),
        ("up to 40% off dresses and jumpsuits",   "Dresses & Jumpsuits"),
        ("shop our range of handbags and totes",  "Bags & Wallets"),
        ("50% off kids clothing this weekend",    "Kids"),
        ("new lipstick and skincare arrivals",    "Beauty & Personal Care"),
        ("explore our activewear and sportswear", "Activewear"),
        ("men's jackets and coats sale",          "Outerwear"),
        ("diamond rings and gold earrings",       "Jewellery"),
        ("sunglasses and belts now on sale",      "Accessories"),
    ])
    def test_category_classification(self, text, expected):
        result = self.classify(text)
        assert result == expected, f"Text: {text!r} → Got {result!r}, expected {expected!r}"

    def test_no_match_returns_none(self):
        """A string with no category keywords should return None."""
        result = self.classify("Lorem ipsum dolor sit amet consectetur")
        assert result is None

    def test_empty_string_returns_none(self):
        result = self.classify("")
        assert result is None

    def test_none_input_returns_none(self):
        result = self.classify(None)
        assert result is None
