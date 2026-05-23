"""
Characterize each discovered page type: cluster x-positions into columns,
cluster y-positions into rows, infer data types, and generate a semantic label.

Operates on the raw text blocks from sampled pages — position-aware analysis
after the position-independent fingerprinting is complete.
"""

from collections import Counter

from .models import (
    SampledPage,
    PageTypeGroup,
    TypeProfile,
    ColumnInfo,
)

# Regex patterns for type inference
import re

_UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}"
    r"-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
_DATE_MMDDYYYY_RE = re.compile(r"^\d{2}/\d{2}/\d{4}$")


class TypeCharacterizer:
    """
    Characterize a PageTypeGroup into a TypeProfile with column schemas.

    X-position clustering tolerance: 2.0 pts (merge positions within 2pt).
    Y-position clustering tolerance: 1.5 pts for same-row, 8.0 pts row gap.
    Column presence threshold: 80% — columns below this are intermittent.
    """

    _X_TOLERANCE: float = 2.0
    _Y_ROW_TOLERANCE: float = 1.5
    _Y_GAP_THRESHOLD: float = 8.0
    _PRESENCE_THRESHOLD: float = 0.80

    def characterize(self, group: PageTypeGroup) -> TypeProfile:
        # Collect all (x, y, text) from all pages in this group
        all_entries: list[tuple[float, float, str]] = []
        for sp in group.sampled_pages:
            for x, y, strings in sp.text_blocks:
                joined = "".join(strings).strip()
                if joined:
                    all_entries.append((x, y, joined))

        if not all_entries:
            return TypeProfile(
                type_id=group.type_id,
                semantic_label="empty",
                estimated_page_count=0,
                rows_per_page=0,
                has_header=False,
                columns=[],
            )

        # Cluster x-positions into columns
        x_clusters = self._cluster_x(all_entries)
        columns = self._build_columns(all_entries, x_clusters, group)

        # Count rows per page from the primary column's y-clusters
        rows_per_page = self._detect_rows_per_page(all_entries, x_clusters)

        # Header detection: the topmost y-position on the first page
        # that contains text with different semantics than the body
        has_header = self._detect_header(all_entries, group)

        # Semantic label
        label = self._generate_label(columns)

        return TypeProfile(
            type_id=group.type_id,
            semantic_label=label,
            estimated_page_count=group.page_count,
            rows_per_page=rows_per_page,
            has_header=has_header,
            columns=columns,
        )

    # ── x-clustering ──────────────────────────────────────────────

    def _cluster_x(
        self, entries: list[tuple[float, float, str]]
    ) -> list[tuple[float, float, float]]:
        """Return list of (center_x, min_x, max_x) for each column."""
        xs = sorted(set(x for x, _y, _t in entries))
        if not xs:
            return []

        clusters: list[list[float]] = [[xs[0]]]
        for x in xs[1:]:
            if x - clusters[-1][-1] <= self._X_TOLERANCE:
                clusters[-1].append(x)
            else:
                clusters.append([x])

        return [
            (sum(c) / len(c), min(c), max(c)) for c in clusters
        ]

    # ── column building ───────────────────────────────────────────

    def _build_columns(
        self,
        entries: list[tuple[float, float, str]],
        x_clusters: list[tuple[float, float, float]],
        group: PageTypeGroup,
    ) -> list[ColumnInfo]:
        columns: list[ColumnInfo] = []
        total_pages = group.page_count

        for idx, (center, xmin, xmax) in enumerate(x_clusters):
            # Collect values at this x-position
            page_has_column: set[int] = set()
            values: list[str] = []
            for x, _y, text in entries:
                if xmin - self._X_TOLERANCE <= x <= xmax + self._X_TOLERANCE:
                    values.append(text)
                    # Track which pages have this column
                    for sp in group.sampled_pages:
                        for sx, _sy, _st in sp.text_blocks:
                            if abs(sx - x) < 0.1:
                                page_has_column.add(sp.page_number)

            if not values:
                continue

            # Compute presence rate
            appearance_rate = len(page_has_column) / max(total_pages, 1)
            presence = (
                "constant" if appearance_rate >= self._PRESENCE_THRESHOLD
                else "intermittent"
            )

            # Infer data type from sample values
            data_type = self._infer_type(values)

            # Generate column name
            name = self._generate_column_name(idx, data_type, values)

            columns.append(ColumnInfo(
                name=name,
                x_center=round(center, 1),
                x_min=round(xmin, 1),
                x_max=round(xmax, 1),
                data_type=data_type,
                presence=presence,
                appearance_rate=round(appearance_rate, 2),
                sample_values=values[:10],
            ))

        return columns

    def _infer_type(self, values: list[str]) -> str:
        sample = [v for v in values if v][:50]
        if not sample:
            return "text"

        uuid_count = sum(1 for v in sample if _UUID_RE.match(v))
        date_count = sum(1 for v in sample if _DATE_MMDDYYYY_RE.match(v))
        int_count = sum(1 for v in sample if v.isdigit())
        total = len(sample)

        if uuid_count / total >= 0.5:
            return "uuid"
        if date_count / total >= 0.5:
            return "datetime"
        if int_count / total >= 0.5:
            return "integer"
        if len(set(sample)) <= 5 and len(sample) >= 3:
            return "enum"
        return "text"

    def _generate_column_name(
        self, idx: int, data_type: str, values: list[str]
    ) -> str:
        type_prefix = {
            "uuid": "id",
            "datetime": "date",
            "integer": "code",
            "enum": "type",
            "text": "text",
        }
        prefix = type_prefix.get(data_type, "col")
        return f"{prefix}_{idx}"

    # ── row detection ─────────────────────────────────────────────

    def _detect_rows_per_page(
        self,
        entries: list[tuple[float, float, str]],
        x_clusters: list[tuple[float, float, float]],
    ) -> int:
        """Cluster y-positions in the primary column (first cluster)."""
        if not x_clusters:
            return 0

        primary_x = x_clusters[0][0]
        ys = sorted(
            set(y for x, y, _t in entries if abs(x - primary_x) < 1.0),
            reverse=True,  # PDF y descends
        )

        if not ys:
            return 0

        # Cluster y values: group within _Y_ROW_TOLERANCE
        clusters: list[list[float]] = [[ys[0]]]
        for y in ys[1:]:
            if abs(y - clusters[-1][-1]) <= self._Y_ROW_TOLERANCE:
                clusters[-1].append(y)
            elif abs(y - clusters[-1][-1]) >= self._Y_GAP_THRESHOLD:
                clusters.append([y])
            else:
                clusters[-1].append(y)

        return len(clusters)

    # ── header detection ──────────────────────────────────────────

    def _detect_header(
        self,
        entries: list[tuple[float, float, str]],
        group: PageTypeGroup,
    ) -> bool:
        """Check if the topmost row contains header text rather than data."""
        if not group.sampled_pages:
            return False

        first_page = group.sampled_pages[0]
        if not first_page.text_blocks:
            return False

        # Topmost y on the first page
        top_y = max(y for _x, y, _s in first_page.text_blocks)
        top_texts = [
            "".join(strings).strip()
            for x, y, strings in first_page.text_blocks
            if abs(y - top_y) < 2.0
        ]

        if not top_texts:
            return False

        # Header indicators: short labels, not UUIDs, not data patterns
        header_keywords = {
            "id", "name", "code", "date", "time", "type",
            "agency", "reason", "search", "total", "networks",
        }
        all_top = " ".join(top_texts).lower()
        if any(kw in all_top for kw in header_keywords):
            return True

        # If top y has only short strings and no UUIDs, it's likely a header
        has_uuid = any(_UUID_RE.match(t) for t in top_texts)
        has_short = all(len(t) < 30 for t in top_texts)
        if has_short and not has_uuid and len(top_texts) <= 6:
            return True

        return False

    # ── semantic label ────────────────────────────────────────────

    def _generate_label(self, columns: list[ColumnInfo]) -> str:
        types = [c.data_type for c in columns]

        if "uuid" in types and "text" in types and "integer" in types:
            return "Agency Roster"
        if "uuid" in types and "text" in types:
            return "Agency List"
        if "datetime" in types and "text" in types:
            return "Time-Series Events"
        if "enum" in types and "text" in types and not ("uuid" in types or "datetime" in types):
            return "Search Results"
        if "uuid" in types and "enum" in types:
            return "Coded Records"
        if all(t == "text" for t in types) and len(columns) <= 2:
            return "Text Table"
        if all(t == "integer" for t in types):
            return "Numeric Table"

        type_counts = Counter(types)
        dominant = type_counts.most_common(1)[0][0]
        return f"Generic ({dominant})"
