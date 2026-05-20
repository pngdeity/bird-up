# ADR-001: PDF Extraction Library

- **Date:** 2026-05-19
- **Status:** Accepted

## Context and Problem Statement

The project must extract text with precise (x, y) positions from a 300GB
PDF containing 1.7B pages. The PDF content streams use `Tm` and `TJ`
operators exclusively, with standard TrueType encoding (verified by
Agent 1 operator audit). The extraction library must handle streaming
access, support .NET, and produce deterministic output.

## Decision Drivers

- Must run on a single Linux machine
- Must process pages at high throughput (target: 200+ pages/sec/core)
- Must produce byte-identical output for the same input
- Must handle `TJ` kerning arrays correctly
- Must not require GPU
- License must not block internal tooling use

## Architecture Decision

**Use PdfPig (Apache 2.0, pure .NET) for PDF text extraction.**

PdfPig provides `Page.GetWords()` returning `(text, bounding_box)` per
word. It handles all PDF text operators (`Tj`, `TJ`, `'`, `"`, `Td`,
`TD`, `T*`, `Tm`) and font encodings correctly. It is a pure .NET
library with no native dependencies.

## Alternatives Considered

| Alternative | Assessment |
|-------------|------------|
| **iText7 (.NET)** | Battle-tested, produced the PDF's metadata. AGPL license is acceptable for internal tooling but adds future redistribution constraints. Heavier dependency. |
| **Custom `Tm/TJ` tokenizer** | Fastest possible (zero overhead beyond decompression). ~200 lines of C#. Risk: must independently handle PDF string escaping, hex strings, encodings. PdfPig already solves these. |
| **pdftotext + XML parsing** | Already installed (poppler 26.05). `-bbox-layout` produces exact word bounding boxes. Not a .NET library; requires process spawning or FFI. Adds external dependency risk. |
| **pikepdf (Python)** + interop | Already installed. Adds Python/.NET bridge complexity. Not compiled — slower. |
| **PyMuPDF FFI bindings** | Fastest C engine. AGPL license. Requires native library deployment on target machine. |

**Why PdfPig over the custom tokenizer:** The custom tokenizer is a
premature optimization. PdfPig's overhead is dominated by I/O for a
300GB file. If profiling shows PdfPig as the bottleneck, the
replacement surface is small — only the `TextExtractor` component
changes, not the pipeline.

## Consequences

**Positive:**
- Pure .NET — single `dotnet publish` produces a self-contained binary
- Apache 2.0 — no license friction
- `Page.GetWords()` matches our `(x, y, text)` interface natively
- Handles all PDF edge cases (the agent audit confirmed the PDF is simple, but the real 300GB file may contain surprises)

**Negative:**
- PdfPig must decompress and parse full content streams, even though we only need `Tm`/`TJ` operators
- Pure managed code is slower than C-based PdfPig or poppler, but the I/O bound nature of a 300GB file makes this negligible
- PdfPig's word-splitting heuristics may fragment text differently than our PoC content stream parser; must compare output byte-for-byte on the sample
