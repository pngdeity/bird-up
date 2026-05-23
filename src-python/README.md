# src-python/ — DEPRECATED

This directory contains the original Python proof-of-concept code using
pikepdf + custom tokenizer for PDF text extraction. It has been superseded
by two things:

1. **C# extraction pipeline** (`src/`) using PdfPig per ADR-001
2. **Python discovery pipeline** (`src/discovery/`) for page type and column
   schema discovery

## Why Deprecated

- ADR-001 chose PdfPig (pure .NET) rather than pikepdf
- ADR-003 chose PdfPig's `GetWords()` API rather than raw content stream
  tokenization
- ADR-004 chose single-machine multi-process, which the C# AOT binary supports
- The custom tokenizer here cannot resolve font encodings for hex-encoded
  text (see Stage 1 validation findings)

## What Lives On

The tokenizer logic from `audit_operators.py` (at project root) has been
refactored into `src/discovery/pipeline.py` for the discovery phase only.
The discovery phase uses Python because it's a one-time pre-extraction step;
the extraction phase uses C# per the ADRs.

## Files

| File | Status |
|------|--------|
| `__init__.py` | Empty package init |
| `align.py` | Row alignment logic — superseded by `src/discovery/arrangement.py` |
| `discover.py` | Page classification — superseded by `src/discovery/type_discoverer.py` |
| `extract.py` | Text extraction — superseded by `src/Pipeline/TextExtractor.cs` |
| `stream_reader.py` | S3 byte-range reader — deferred, not in current scope |
| `tokenizer.py` | Custom PDF tokenizer — superseded by PdfPig's internal tokenizer |

## Removal

This directory will be removed once the C# extraction pipeline passes
integration tests against the real PDFs. Until then, it serves as a
reference for the extraction logic.
