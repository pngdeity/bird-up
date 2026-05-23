# bird-up

PDF extraction pipeline for structured data reconstruction from
machine-generated spreadsheet exports (Sycamore IL Police Department).

## Architecture

```
PDF → [Discovery: Python/pikepdf] → schema.json
        → [Extraction: C#/PdfPig]  → data.parquet
```

| Phase | Language | Key Library | Purpose |
|-------|----------|-------------|---------|
| Discovery | Python 3.11 | pikepdf | Unsupervised page type + column schema discovery |
| Extraction | C# / .NET 10 | PdfPig | Content-aware text extraction per schema |
| Infrastructure | OpenTofu | AWS EC2+S3 | Deployable, single-machine extraction |

## Project Structure

```
src/                  C# extraction pipeline (PdfPig + Parquet.NET)
├── Models/           Data types: ExtractedWord, ColumnSchema, etc.
├── Pipeline/         Components: PageClassifier, TextExtractor, etc.
└── Program.cs        CLI entry point

src/discovery/        Python discovery pipeline (pikepdf)
├── models.py         Typed dataclasses for inter-component contracts
├── fingerprinter.py  Content-based 8-dimensional page fingerprinting
├── type_discoverer.py  Bitmap hashing → Jaccard structural merging
├── characterizer.py  Per-type column/row discovery, type inference
├── arrangement.py    Block/cycle detection
├── schema_writer.py  JSON output (contract with C# pipeline)
└── pipeline.py       Orchestrator — the only cross-component import

src-python/           DEPRECATED — legacy PoC. See README there.

infra/                OpenTofu IaC — modules for network, storage, compute
doc/                  Architecture Decision Records + test design
data/                 PDF files (not committed)
├── sample/           Synthetic test PDFs + sample-calibrated schema
└── real/             Production PDFs (redacted)
```

## Documentation

| Document | Description |
|----------|-------------|
| `doc/adr/001–006` | Architecture Decision Records (all Accepted) |
| `doc/tdd/001–006` | Test-Driven Design specs for C# components |
| `doc/agent-orchestration-research-2026.md` | Research notes on agent orchestration |
| `src/discovery/README.md` | Discovery pipeline details |
| `src-python/README.md` | Legacy code status |
| `data/real/README.md` | Stage 1 validation results |

## Quick Start

### Discovery (Python)

```bash
pip install pikepdf
python -m src.discovery.pipeline --pdf data/real/example.pdf --output schema.json
```

### Extraction (C#)

```bash
dotnet run --project src/ -- --pdf data/real/example.pdf --schema schema.json --output output.parquet
```

### Infrastructure

```bash
cd infra && just init && just plan && just apply
```

## Dependencies

- .NET 10 SDK
- Python >= 3.11 with pikepdf >= 9.0
- OpenTofu >= 1.6 (IaC only)
