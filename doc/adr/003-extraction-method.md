# ADR-003: Text Extraction Method

- **Date:** 2026-05-19
- **Status:** Accepted

## Context and Problem Statement

The PDF is a spreadsheet printed to PDF — every character is placed
at exact (x, y) coordinates via `Tm` and `TJ` operators. No table
borders, no tagged structure, no Form XObjects, no non-standard fonts
(verified by Agent 1). Two extraction approaches exist: parse the raw
content stream operators, or use a higher-level tool that renders and
extracts words.

## Decision Drivers

- Must produce deterministic output (same input → same output)
- Must preserve word grouping (e.g., "Houston" "TX" "PD" are 3 words at 3 positions in the stream but represent one agency name)
- Must handle multiline cells (Set B time_frame spans 3 text blocks)
- Must not require heuristics that could vary between library versions

## Architecture Decision

**Use PdfPig's `Page.GetWords()` API for word-level extraction. Use
x-position clustering to reassemble words into columns.**

The content stream is the ground truth. PdfPig reads it and returns
`IReadOnlyList<Word>` per page with exact bounding boxes. We classify
pages, group words by x-position into columns, and group by y-position
into rows. The column-to-x mapping is provided by a configuration file
(`schema.json`), not discovered at runtime.

## Alternatives Considered

| Alternative | Assessment |
|-------------|------------|
| **Raw content stream parsing (`Tm`/`TJ` tokenizer)** | Fastest, but must independently handle PDF string escaping, hex strings, and kerning array decoding. PdfPig already does this. The custom tokenizer is a fallback if PdfPig throughput is insufficient. |
| **`pdftotext -bbox-layout`** | Already installed. XML output with per-word bounding boxes. Requires spawning an external process per page range. Adds process management complexity. Useful as an independent verification tool (Agent 9 uses it for OCR validation). |
| **pdfplumber (Python)** | Already installed. `extract_words()` returns word bounding boxes. Would require Python/.NET interop or a separate pre-processing step. Not justified when PdfPig provides the same data natively in .NET. |
| **OCR (Tesseract)** | Would treat the PDF as images. Accuracy loss compared to reading the source text operators. Only appropriate for scanned PDFs, not machine-generated ones. |

## Consequences

**Positive:**
- PdfPig handles all PDF text operators correctly — no custom parsing code to maintain
- Word grouping is deterministic and reproducible
- Schema config decouples column positions from extraction logic

**Negative:**
- PdfPig groups characters into words heuristically (x-spacing threshold). If the kerning in `TJ` arrays confuses this heuristic, word boundaries may differ from the PoC content stream parser. Must verify byte-identical output on the sample.
- Some word fragmentation is acceptable if column reassembly (x-position clustering) merges adjacent words correctly
