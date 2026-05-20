"""Page type alignment and cycle detection."""


def detect_cycle_period(sequence: list) -> int | None:
    """Detect repeating cycle period in page type sequence.

    Returns the period length, or None if no consistent cycle detected.
    A cycle exists if for some period p, sequence[i] == sequence[i % p]
    for all i from p to len(sequence)-1.
    """
    if len(sequence) < 4:
        return None

    for period in range(1, min(len(sequence) // 2 + 1, 20)):
        matches = all(
            sequence[i] == sequence[i % period]
            for i in range(period, len(sequence))
        )
        if matches:
            return period

    return None


def detect_contiguous_blocks(sequence: list) -> list:
    """Detect contiguous blocks of identical values.

    Returns list of (start_idx, end_idx, value) tuples.
    """
    if not sequence:
        return []

    blocks = []
    current_start = 0
    current_val = sequence[0]

    for i in range(1, len(sequence)):
        if sequence[i] != current_val:
            blocks.append((current_start, i - 1, current_val))
            current_start = i
            current_val = sequence[i]

    blocks.append((current_start, len(sequence) - 1, current_val))
    return blocks


def align_repeating_cycle(page_types: list, period: int = 3) -> dict:
    """Align pages with a repeating cycle into a structured format.

    Returns dict mapping cycle position (0..period-1) to list of page indices.
    """
    alignment = {i: [] for i in range(period)}
    for idx, ptype in enumerate(page_types):
        pos = idx % period
        alignment[pos].append((idx, ptype))
    return alignment


def map_single_row(pages: list, rows: list) -> dict:
    """Map a single row across page sets.

    pages: list of (page_index, row_data) tuples.
    Returns dict with page -> row mapping.
    """
    return dict(pages)


def merge_row_triplets(set_a_rows: list, set_b_rows: list, set_c_rows: list) -> list:
    """Merge aligned row data from three page sets into combined rows.

    Each input is a list of dicts representing rows from each set.
    Output is a list of merged dicts.
    """
    min_len = min(len(set_a_rows), len(set_b_rows), len(set_c_rows))
    merged = []

    for i in range(min_len):
        combined = {}
        combined.update(set_a_rows[i])
        combined.update(set_b_rows[i])
        combined.update(set_c_rows[i])
        combined['row_index'] = i
        merged.append(combined)

    return merged
