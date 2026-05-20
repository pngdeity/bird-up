"""Text block extraction from PDF content streams."""

from .tokenizer import tokenize_content_stream

import pikepdf


def get_page_contents_array(page) -> bytes:
    """Get raw content stream bytes, handling both single streams and Arrays of streams."""
    contents = page.Contents
    if isinstance(contents, pikepdf.Array):
        raw = b''
        for stream in contents:
            raw += stream.read_bytes()
        return raw
    return contents.read_bytes()


def text_from_tj(token_strings: list) -> str:
    """Join individual character strings from a TJ array into a single string."""
    return ''.join(token_strings)


def extract_blocks_with_strings(raw: bytes, target_x: float, tolerance: float = 0.05) -> list:
    """Extract text blocks at a specific x-position from a content stream.

    Returns list of (x, y, list_of_strings) tuples where list_of_strings
    contains the raw string elements from the TJ/Tj operator.
    """
    tokens = tokenize_content_stream(raw)
    results = []

    tm = [1.0, 0.0, 0.0, 1.0, 0.0, 0.0]
    tlm = [1.0, 0.0, 0.0, 1.0, 0.0, 0.0]

    i = 0
    n = len(tokens)

    while i < n:
        ttype, tval = tokens[i]

        if ttype == 'operator':
            if tval == 'BT':
                tm = [1.0, 0.0, 0.0, 1.0, 0.0, 0.0]
                tlm = [1.0, 0.0, 0.0, 1.0, 0.0, 0.0]

            elif tval == 'ET':
                pass

            elif tval == 'Tm':
                if i >= 6:
                    nums = []
                    for k in range(i - 6, i):
                        if tokens[k][0] == 'number':
                            nums.append(float(tokens[k][1]))
                    if len(nums) == 6:
                        tm = nums[:]
                        tlm = nums[:]

            elif tval == 'Td':
                if i >= 2:
                    nums = []
                    for k in range(i - 2, i):
                        if tokens[k][0] == 'number':
                            nums.append(float(tokens[k][1]))
                    if len(nums) == 2:
                        tlm[4] += nums[0]
                        tlm[5] += nums[1]
                        tm = tlm[:]

            elif tval == 'TD':
                if i >= 2:
                    nums = []
                    for k in range(i - 2, i):
                        if tokens[k][0] == 'number':
                            nums.append(float(tokens[k][1]))
                    if len(nums) == 2:
                        tlm[4] += nums[0]
                        tlm[5] += nums[1]
                        tm = tlm[:]

            elif tval == "'":
                tlm[4] = 0.0
                tm = tlm[:]
                if i >= 1 and tokens[i - 1][0] == 'string':
                    x = tm[4]
                    y = tm[5]
                    if abs(x - target_x) < tolerance:
                        results.append((x, y, [tokens[i - 1][1]]))

            elif tval == '"':
                if i >= 3:
                    strs = [tokens[k][1] for k in range(i - 3, i) if tokens[k][0] == 'string']
                    if strs:
                        x = tm[4]
                        y = tm[5]
                        if abs(x - target_x) < tolerance:
                            results.append((x, y, strs))

            elif tval == 'T*':
                tlm[4] = 0.0
                tm = tlm[:]

            elif tval == 'Tj':
                if i >= 1 and tokens[i - 1][0] == 'string':
                    x = tm[4]
                    y = tm[5]
                    if abs(x - target_x) < tolerance:
                        results.append((x, y, [tokens[i - 1][1]]))

            elif tval == 'TJ':
                depth = 0
                j = i - 1
                while j >= 0:
                    if tokens[j][0] == 'array_end':
                        depth += 1
                    elif tokens[j][0] == 'array_start':
                        if depth == 0:
                            break
                        depth -= 1
                        if depth == 0:
                            break
                    j -= 1

                if j >= 0:
                    strings = []
                    for k in range(j + 1, i):
                        if tokens[k][0] == 'string':
                            strings.append(tokens[k][1])
                    if strings:
                        x = tm[4]
                        y = tm[5]
                        if abs(x - target_x) < tolerance:
                            results.append((x, y, strings))

        i += 1

    return results


def extract_all_text_blocks(raw: bytes) -> list:
    """Extract ALL text blocks regardless of x-position.

    Returns list of (x, y, assembled_text) tuples.
    """
    tokens = tokenize_content_stream(raw)
    results = []

    tm = [1.0, 0.0, 0.0, 1.0, 0.0, 0.0]
    tlm = [1.0, 0.0, 0.0, 1.0, 0.0, 0.0]

    i = 0
    n = len(tokens)

    while i < n:
        ttype, tval = tokens[i]

        if ttype == 'operator':
            if tval == 'BT':
                tm = [1.0, 0.0, 0.0, 1.0, 0.0, 0.0]
                tlm = [1.0, 0.0, 0.0, 1.0, 0.0, 0.0]

            elif tval == 'ET':
                pass

            elif tval == 'Tm':
                if i >= 6:
                    nums = []
                    for k in range(i - 6, i):
                        if tokens[k][0] == 'number':
                            nums.append(float(tokens[k][1]))
                    if len(nums) == 6:
                        tm = nums[:]
                        tlm = nums[:]

            elif tval == 'Td':
                if i >= 2:
                    nums = []
                    for k in range(i - 2, i):
                        if tokens[k][0] == 'number':
                            nums.append(float(tokens[k][1]))
                    if len(nums) == 2:
                        tlm[4] += nums[0]
                        tlm[5] += nums[1]
                        tm = tlm[:]

            elif tval == 'TD':
                if i >= 2:
                    nums = []
                    for k in range(i - 2, i):
                        if tokens[k][0] == 'number':
                            nums.append(float(tokens[k][1]))
                    if len(nums) == 2:
                        tlm[4] += nums[0]
                        tlm[5] += nums[1]
                        tm = tlm[:]

            elif tval == 'T*':
                tlm[4] = 0.0
                tm = tlm[:]

            elif tval == 'Tj':
                if i >= 1 and tokens[i - 1][0] == 'string':
                    results.append((tm[4], tm[5], tokens[i - 1][1]))

            elif tval == "'":
                tlm[4] = 0.0
                tm = tlm[:]
                if i >= 1 and tokens[i - 1][0] == 'string':
                    results.append((tm[4], tm[5], tokens[i - 1][1]))

            elif tval == '"':
                if i >= 3:
                    strs = [tokens[k][1] for k in range(i - 3, i) if tokens[k][0] == 'string']
                    if strs:
                        results.append((tm[4], tm[5], ''.join(strs)))

            elif tval == 'TJ':
                depth = 0
                j = i - 1
                while j >= 0:
                    if tokens[j][0] == 'array_end':
                        depth += 1
                    elif tokens[j][0] == 'array_start':
                        if depth == 0:
                            break
                        depth -= 1
                        if depth == 0:
                            break
                    j -= 1

                if j >= 0:
                    strings = [tokens[k][1] for k in range(j + 1, i) if tokens[k][0] == 'string']
                    if strings:
                        results.append((tm[4], tm[5], ''.join(strings)))

        i += 1

    return results


def cluster_y_positions(blocks: list, row_gap_threshold: float = 15.0) -> list:
    """Cluster text blocks into rows by y-position proximity.

    Returns list of (y_center, [blocks_in_row]) sorted by y descending.
    """
    if not blocks:
        return []

    sorted_blocks = sorted(blocks, key=lambda b: b[1], reverse=True)

    rows = []
    current_row_y = sorted_blocks[0][1]
    current_row_blocks = [sorted_blocks[0]]

    for block in sorted_blocks[1:]:
        if abs(block[1] - current_row_y) < row_gap_threshold:
            current_row_blocks.append(block)
        else:
            rows.append((current_row_y, current_row_blocks))
            current_row_y = block[1]
            current_row_blocks = [block]

    if current_row_blocks:
        rows.append((current_row_y, current_row_blocks))

    return rows


def group_into_rows(column_data: dict, row_gap_threshold: float = 15.0) -> list:
    """Group column data into rows.

    column_data: dict mapping x_position -> list of (y, text) tuples.
    Returns list of dicts, each representing a row with column values.
    """
    all_y_positions = set()
    for x_pos, cells in column_data.items():
        for y, text in cells:
            all_y_positions.add(round(y, 1))

    sorted_y = sorted(all_y_positions, reverse=True)

    unique_rows = []
    seen = set()
    for y in sorted_y:
        y_bucket = round(y, 1)
        if y_bucket not in seen:
            seen.add(y_bucket)
            unique_rows.append(y_bucket)

    rows = []
    for y in unique_rows:
        row = {'_y': y}
        for x_pos, cells in column_data.items():
            match = None
            for cell_y, text in cells:
                if abs(cell_y - y) < row_gap_threshold:
                    match = text
                    break
            row[str(x_pos)] = match
        rows.append(row)

    return rows


def get_page_signature(raw: bytes) -> set:
    """Get the set of unique x-positions from Tm operators on a page."""
    tokens = tokenize_content_stream(raw)
    x_positions = set()

    for idx, (ttype, tval) in enumerate(tokens):
        if ttype == 'operator' and tval == 'Tm':
            nums = []
            for k in range(max(0, idx - 6), idx):
                if tokens[k][0] == 'number':
                    nums.append(float(tokens[k][1]))
            if len(nums) == 6:
                x_positions.add(round(nums[4], 1))

    return x_positions
