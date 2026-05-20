"""Page set discovery: classify pages and detect repeating patterns."""

from .extract import get_page_contents_array, get_page_signature


def discover_page_types(pdf_path: str, sample_stride: int = 1) -> dict:
    """Discover page types in a PDF by x-position signature.

    Returns a dict with discovered sets, boundaries, and metadata.
    """
    import pikepdf

    pdf = pikepdf.open(pdf_path)
    total_pages = len(pdf.pages)

    page_signatures = []
    for page_idx in range(0, total_pages, sample_stride):
        page = pdf.pages[page_idx]
        raw = get_page_contents_array(page)
        sig = get_page_signature(raw)
        page_signatures.append((page_idx + 1, sig))

    pdf.close()

    unique_sigs = {}
    for page_num, sig in page_signatures:
        key = tuple(sorted(sig))
        if key not in unique_sigs:
            unique_sigs[key] = {'pages': [], 'x_positions': list(key)}
        unique_sigs[key]['pages'].append(page_num)

    sets = []
    for sig_key, data in sorted(unique_sigs.items(), key=lambda x: -len(x[1]['pages'])):
        pages = data['pages']
        if len(pages) >= 100:
            page_range = [pages[0], pages[-1]] if len(pages) > 1 else [pages[0], pages[0]]
            sets.append({
                'signature': data['x_positions'],
                'page_count': len(pages),
                'page_range': page_range,
                'sample_pages': pages[:5],
            })

    result = {
        'total_pages': total_pages,
        'pages_sampled': len(page_signatures),
        'unique_signatures': len(unique_sigs),
        'discovered_sets': sets,
    }
    return result


def detect_cycle_period(sequence: list) -> int:
    """Detect repeating cycle period in page type sequence.

    Returns the period length, or 0 if no cycle detected.
    """
    if len(sequence) < 4:
        return 0

    for period in range(1, min(len(sequence) // 2 + 1, 10)):
        if all(sequence[i] == sequence[i % period] for i in range(period, len(sequence))):
            return period

    return 0


def detect_contiguous_blocks(sequence: list, block_size: int) -> list:
    """Detect contiguous block boundaries in a sequence.

    Returns list of (start_idx, end_idx) tuples for each block.
    """
    blocks = []
    i = 0
    while i < len(sequence):
        val = sequence[i]
        j = i
        while j < len(sequence) and sequence[j] == val:
            j += 1
        if j - i >= block_size:
            blocks.append((i, j - 1))
        i = j
    return blocks


def discover_output_schema(page_signatures: list) -> dict:
    """Build a structured output from discovered page signatures.

    Returns a dict matching the expected discovery output schema.
    """
    unique_types = sorted(set(s for s in page_signatures if s is not None))

    sets = []
    for t in unique_types:
        indices = [i for i, s in enumerate(page_signatures) if s == t]
        sets.append({
            'type': t,
            'page_count': len(indices),
            'page_range': [indices[0] + 1, indices[-1] + 1],
            'indices': indices[:10],
        })

    cycle_period = detect_cycle_period(page_signatures)

    blocks = []
    if cycle_period > 0:
        blocks = detect_contiguous_blocks(page_signatures, cycle_period)

    return {
        'num_types': len(unique_types),
        'types': unique_types,
        'sets': sets,
        'cycle_period': cycle_period,
        'block_count': len(blocks),
        'blocks': [{'start': b[0], 'end': b[1], 'type': page_signatures[b[0]] if b[0] < len(page_signatures) else None} for b in blocks],
    }
