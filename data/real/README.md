# real/

Production PDFs from Sycamore IL Police Department, redacted.

## Files

| File | Pages | Stage 1 Status |
|------|-------|----------------|
| `12_1_2024-12_31_2024-Sycamore IL PD -Audit-Redacted.pdf` | 64 | Text extracted but garbled — hex strings, unresolved font encoding |
| `12_1_2024-12_31_2024-Sycamore IL PD -Network-Audit-Redacted.pdf` | 74,941 | **PASS** — text readable, string literals |
| `1_1_2025-1_31_2025-Sycamore IL PD -Audit-Redacted.pdf` | 56 | Garbled (hex strings) |
| `1_1_2025-1_31_2025-Sycamore IL PD -Network-Audit-Redacted.pdf` | 71,345 | **PASS** — text readable |
| `2_1_2025-2_28_2025-Sycamore IL PD -Audit-Redacted.pdf` | 37 | Garbled (hex strings) |
| `2_1_2025-2_28_2025-Sycamore IL PD -Network-Audit-Redacted.pdf` | 71,195 | **PASS** — text readable |
| `SharedNetworks_2026_April_22.pdf` | 108 | Garbled (hex strings) |

## Stage 1 Validation (2026-05-23)

The discovery pipeline tokenizer (Python/pikepdf) was run against page 1
of each file. Three Network-Audit files passed — text extracted correctly
from PDF string literals `(text)`. Four files use hex-encoded text
`<hex>` with custom font encodings. The font's Encoding dictionary and
ToUnicode CMap are inherited from parent page tree objects and not
directly accessible via `page.Resources`. PdFpig (C#) resolves these
automatically — this validates ADR-001's decision.

**Next**: Run discovery pipeline against the 3 PASS files.
**Deferred**: The 4 garbled files await PdfPig integration for text extraction.
