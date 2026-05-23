"""
Detect the arrangement pattern of page types across a PDF.

Given an ordered list of page indices and their assigned type IDs,
determines whether types appear in contiguous blocks, a repeating
cycle, or an irregular pattern.
"""

from .models import (
    PageTypeGroup,
    TypeDiscoveryResult,
    ArrangementMap,
    ArrangementKind,
    PageRange,
)


class ArrangementDetector:
    """
    Detects page type arrangement from sample data.

    Contiguous block detection: run-length encode the type sequence.
    Cycle detection: autocorrelation over the label sequence.
    Fallback: irregular (no reliable pattern detected).
    """

    _CYCLE_CONFIDENCE_THRESHOLD: float = 0.95  # 95% match required

    def detect(
        self,
        result: TypeDiscoveryResult,
        all_sampled_pages: list[int],  # ordered list of all page numbers sampled
        total_pages: int,
    ) -> ArrangementMap:
        if not result.groups or len(all_sampled_pages) < 2:
            return ArrangementMap(kind=ArrangementKind.IRREGULAR)

        # Build ordered label sequence
        labels = self._build_label_sequence(result, all_sampled_pages)
        if len(labels) < 2:
            return ArrangementMap(kind=ArrangementKind.IRREGULAR)

        # Try contiguous first (more common for spreadsheet exports)
        contiguous = self._detect_contiguous(labels, result, total_pages)
        if contiguous is not None:
            return contiguous

        # Try cycle
        cycle = self._detect_cycle(labels, result)
        if cycle is not None:
            return cycle

        return ArrangementMap(kind=ArrangementKind.IRREGULAR)

    # ── label sequence ────────────────────────────────────────────

    def _build_label_sequence(
        self,
        result: TypeDiscoveryResult,
        all_sampled_pages: list[int],
    ) -> list[int]:
        """Map every sampled page number to its type ID."""
        page_to_type: dict[int, int] = {}
        for group in result.groups:
            for sp in group.sampled_pages:
                page_to_type[sp.page_number] = group.type_id

        return [page_to_type.get(p, -1) for p in all_sampled_pages]

    # ── contiguous detection ──────────────────────────────────────

    def _detect_contiguous(
        self,
        labels: list[int],
        result: TypeDiscoveryResult,
        total_pages: int,
    ) -> ArrangementMap | None:
        """
        Run-length encode the sequence. If every run length is >= 1
        and no label appears in more than one non-adjacent run,
        treat as contiguous blocks.
        """
        if all(l == labels[0] for l in labels):
            return None  # single type — not useful to call contiguous

        runs: list[tuple[int, int]] = []  # (label, run_length)
        current_label = labels[0]
        current_len = 1

        for label in labels[1:]:
            if label == current_label:
                current_len += 1
            else:
                runs.append((current_label, current_len))
                current_label = label
                current_len = 1
        runs.append((current_label, current_len))

        # Check no label reappears after switching away
        seen_labels: set[int] = set()
        for label, _length in runs:
            if label in seen_labels:
                return None  # non-contiguous — label reappeared
            seen_labels.add(label)

        # Build PageRange blocks (approximate — sample-to-sample)
        # Block boundaries are between the last page of one run and
        # the first page of the next run in the sampled sequence.
        blocks: list[PageRange] = []
        sample_idx = 0

        for run_idx, (label, run_len) in enumerate(runs):
            # Find sampled pages for this run
            run_samples: list[int] = []
            for i in range(run_idx):
                run_samples = []  # Reset
            # Actually, we need the actual page numbers
            pass

        # Rebuild using the actual sampled page numbers
        # We need the page-to-type map again
        blocks = self._build_contiguous_blocks(result, labels, total_pages)

        return ArrangementMap(
            kind=ArrangementKind.CONTIGUOUS_BLOCKS,
            blocks=blocks,
        )

    def _build_contiguous_blocks(
        self,
        result: TypeDiscoveryResult,
        labels: list[int],
        total_pages: int,
    ) -> list[PageRange]:
        """Build PageRange blocks from the label sequence and known page numbers."""
        page_to_type: dict[int, int] = {}
        for group in result.groups:
            for sp in group.sampled_pages:
                page_to_type[sp.page_number] = group.type_id

        sorted_pages = sorted(page_to_type.keys())

        blocks: list[PageRange] = []
        if not sorted_pages:
            return blocks

        current_type = page_to_type[sorted_pages[0]]
        block_start = sorted_pages[0]

        for i in range(1, len(sorted_pages)):
            pn = sorted_pages[i]
            ptype = page_to_type[pn]
            if ptype != current_type:
                # Estimate boundary: halfway between the last page of old
                # type and first page of new type
                boundary = (sorted_pages[i - 1] + pn) // 2
                blocks.append(
                    PageRange(
                        start=block_start,
                        end=boundary,
                        type_id=current_type,
                    )
                )
                block_start = boundary + 1
                current_type = ptype

        blocks.append(
            PageRange(
                start=block_start,
                end=total_pages,
                type_id=current_type,
            )
        )

        return blocks

    # ── cycle detection ───────────────────────────────────────────

    def _detect_cycle(
        self,
        labels: list[int],
        result: TypeDiscoveryResult,
    ) -> ArrangementMap | None:
        """Try autocorrelation on the label sequence."""
        n = len(labels)
        max_period = min(n // 2, 20)

        best_period: int | None = None
        best_confidence: float = 0.0

        for period in range(2, max_period + 1):
            matches = 0
            comparisons = 0
            for i in range(n - period):
                if labels[i] >= 0 and labels[i + period] >= 0:
                    comparisons += 1
                    if labels[i] == labels[i + period]:
                        matches += 1

            if comparisons > 0:
                confidence = matches / comparisons
                if confidence > best_confidence:
                    best_confidence = confidence
                    best_period = period

        if (
            best_period is not None
            and best_confidence >= self._CYCLE_CONFIDENCE_THRESHOLD
        ):
            # Build the pattern from the first cycle
            pattern = [labels[i] for i in range(best_period) if labels[i] >= 0]
            return ArrangementMap(
                kind=ArrangementKind.REPEATING_CYCLE,
                cycle_period=best_period,
                cycle_pattern=pattern,
                confidence=round(best_confidence, 3),
            )

        return None
