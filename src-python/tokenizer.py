"""PDF content stream tokenizer."""


def tokenize_content_stream(data: bytes) -> list:
    """Tokenize a PDF content stream into (type, value) tuples.

    Returns a list of (token_type, token_value) tuples.
    token_type: 'operator', 'number', 'name', 'string', 'array_start',
                'array_end', 'dict_start', 'dict_end', 'hex_string',
                'comment'
    """
    tokens = []
    i = 0
    n = len(data)

    while i < n:
        b = data[i]

        if b in (0, 9, 10, 12, 13, 32):
            i += 1
            continue

        if b == 0x25:
            j = i + 1
            while j < n and data[j] not in (10, 13):
                j += 1
            i = j
            continue

        if b == 0x3C and i + 1 < n and data[i + 1] == 0x3C:
            tokens.append(('dict_start', '<<'))
            i += 2
            continue

        if b == 0x3C:
            j = i + 1
            while j < n and data[j] != 0x3E:
                j += 1
            tokens.append(('hex_string', data[i + 1:j].decode('latin-1', errors='replace')))
            i = j + 1
            continue

        if b == 0x3E and i + 1 < n and data[i + 1] == 0x3E:
            tokens.append(('dict_end', '>>'))
            i += 2
            continue

        if b == 0x5B:
            tokens.append(('array_start', '['))
            i += 1
            continue

        if b == 0x5D:
            tokens.append(('array_end', ']'))
            i += 1
            continue

        if b == 0x2F:
            j = i + 1
            while j < n and data[j] not in (0, 9, 10, 12, 13, 32, 0x28, 0x29, 0x3C, 0x3E, 0x5B, 0x5D, 0x7B, 0x7D, 0x2F, 0x25):
                j += 1
            tokens.append(('name', data[i:j].decode('latin-1', errors='replace')))
            i = j
            continue

        if b == 0x28:
            depth = 1
            j = i + 1
            while j < n and depth > 0:
                if data[j] == 0x28 and not (j > i + 1 and data[j - 1] == 0x5C):
                    depth += 1
                elif data[j] == 0x29 and not (j > i + 1 and data[j - 1] == 0x5C):
                    depth -= 1
                j += 1
            tokens.append(('string', data[i + 1:j - 1].decode('latin-1', errors='replace')))
            i = j
            continue

        is_number = b in range(0x30, 0x3A) or b in (0x2B, 0x2D, 0x2E)
        j = i
        while j < n and data[j] not in (0, 9, 10, 12, 13, 32, 0x28, 0x29, 0x3C, 0x3E, 0x5B, 0x5D, 0x7B, 0x7D, 0x2F, 0x25):
            j += 1
        raw = data[i:j].decode('latin-1', errors='replace')

        if is_number:
            try:
                float(raw)
                tokens.append(('number', raw))
            except ValueError:
                tokens.append(('operator', raw))
        else:
            tokens.append(('operator', raw))

        i = j

    return tokens


KNOWN_OPERATORS = {
    "Tj", "TJ", "'", '"', "Tc", "Tw", "Tz", "Ts", "Tr", "Tf",
    "Td", "TD", "Tm", "T*", "BT", "ET", "Do", "q", "Q", "cm",
    "w", "J", "j", "M", "d", "ri", "i", "gs", "CS", "cs", "SC",
    "sc", "SCN", "scn", "G", "g", "RG", "rg", "K", "k", "m", "l",
    "c", "v", "y", "h", "re", "S", "s", "f", "F", "f*", "B", "B*",
    "b", "b*", "n", "W", "W*", "BMC", "BDC", "EMC", "MP", "DP",
    "BX", "EX", "d0", "d1", "BI", "ID", "EI", "sh",
}


def extract_operators_from_tokens(tokens: list) -> list:
    """Extract operator names from a token list."""
    ops = []
    for ttype, tval in tokens:
        if ttype == 'operator' and tval in KNOWN_OPERATORS:
            ops.append(tval)
    return ops
