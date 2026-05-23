"""
Compute a PageFingerprint from extracted text blocks.
The fingerprint captures WHAT data appears on the page,
independent of WHERE it appears (x/y positions).
"""

import re
from .models import PageFingerprint

# UUIDv4 pattern: 8-4-4-4-12 hex digits
_UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}"
    r"-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)

# Date/time patterns
_DATE_MMDDYYYY_RE = re.compile(r"^\d{2}/\d{2}/\d{4}$")
_DATE_MONTH_DAY_RE = re.compile(r"^\w{3}\s+\d{1,2}$")

# Law enforcement agency name pattern:
# {City/County words} {2-char state abbrev} {PD|SO|Sheriff|Police}
_AGENCY_PARTS = {
    "PD", "SO", "Sheriff", "Police", "DPS", "MHP",
    "DNR", "DOC", "DOI", "USMS", "DEA", "FBI", "ATF",
    "CBP", "ICE", "USSS", "NCIS", "DOT",
}


class PageFingerprinter:
    """
    Compute a PageFingerprint from a list of text blocks.

    Each text block is (x, y, [strings]) where strings form the cell text.
    The fingerprinter extracts 11 features:
      8 boolean: has_uuid, has_date, has_timezone, has_star_marker,
                 has_small_enum, has_agency, has_integer, has_free_text
      3 numeric: text_block_count, unique_text_ratio, avg_text_length
    """

    def fingerprint(
        self, text_blocks: list[tuple[float, float, list[str]]]
    ) -> PageFingerprint:
        texts = self._extract_texts(text_blocks)
        return PageFingerprint(
            has_uuid=self._has_uuid(texts),
            has_date=self._has_date(texts),
            has_timezone=self._has_timezone(texts),
            has_star_marker=self._has_star_marker(texts),
            has_small_enum=self._has_small_enum(texts),
            has_agency=self._has_agency(texts),
            has_integer=self._has_integer(texts),
            has_free_text=self._has_free_text(texts),
            text_block_count=len(texts),
            unique_text_ratio=self._unique_ratio(texts),
            avg_text_length=self._avg_length(texts),
        )

    # ── private helpers ───────────────────────────────────────────

    @staticmethod
    def _extract_texts(
        blocks: list[tuple[float, float, list[str]]],
    ) -> list[str]:
        out: list[str] = []
        for _x, _y, strings in blocks:
            joined = "".join(strings).strip()
            if joined:
                out.append(joined)
        return out

    @staticmethod
    def _has_uuid(texts: list[str]) -> bool:
        return any(_UUID_RE.match(t) for t in texts)

    @staticmethod
    def _has_date(texts: list[str]) -> bool:
        return any(
            _DATE_MMDDYYYY_RE.match(t) or _DATE_MONTH_DAY_RE.match(t)
            for t in texts
        )

    @staticmethod
    def _has_timezone(texts: list[str]) -> bool:
        return any("AM UTC" in t or "PM UTC" in t for t in texts)

    @staticmethod
    def _has_star_marker(texts: list[str]) -> bool:
        return any(t == "***" for t in texts)

    @staticmethod
    def _has_small_enum(texts: list[str]) -> bool:
        short = [t for t in texts if len(t) <= 20]
        if len(short) < 3:
            return False
        unique = set(short)
        return len(unique) <= 5 and len(unique) < len(short) * 0.5

    @staticmethod
    def _has_agency(texts: list[str]) -> bool:
        for t in texts:
            parts = t.split()
            if len(parts) >= 2:
                # Check if last word is a known agency type
                last = parts[-1].upper().rstrip("])")
                if last in _AGENCY_PARTS:
                    # Check for 2-char state abbreviation
                    for j in range(len(parts) - 1):
                        word = parts[j].upper()
                        if len(word) == 2 and word.isalpha():
                            return True
        return False

    @staticmethod
    def _has_integer(texts: list[str]) -> bool:
        return any(t.isdigit() for t in texts if t)

    @staticmethod
    def _has_free_text(texts: list[str]) -> bool:
        return any(len(t) > 30 for t in texts)

    @staticmethod
    def _unique_ratio(texts: list[str]) -> float:
        n = len(texts)
        if n == 0:
            return 0.0
        return len(set(texts)) / n

    @staticmethod
    def _avg_length(texts: list[str]) -> float:
        n = len(texts)
        if n == 0:
            return 0.0
        return sum(len(t) for t in texts) / n
