# src/discovery/ — Page Type Discovery Pipeline

Python-based unsupervised page type and column schema discovery.
Runs ONCE per PDF as a pre-extraction step. Outputs a `schema.json`
consumed by the C# extraction pipeline.

## Design

| Principle | Implementation |
|-----------|---------------|
| Zero prior knowledge | Discovers types from content, not pre-configured x-positions |
| Content-based | Fingerprints pages by WHAT data appears, not WHERE |
| Per-file schema | Each PDF gets its own calibrated `schema.json` |
| Human review gate | Outputs `needs_review` verdict — never auto-applies |
| Clean separation | Typed dataclass contracts between components, no spaghetti |

## Components

| File | Role |
|------|------|
| `models.py` | Typed dataclasses: PageFingerprint, TypeProfile, ArrangementMap, FileSchema |
| `page_sampler.py` | Logarithmic page sampling |
| `fingerprinter.py` | 8 boolean + 3 numeric features per page |
| `type_discoverer.py` | Bitmap hashing → structural Jaccard merging |
| `characterizer.py` | Per-type column x-clustering, row detection, data type inference |
| `arrangement.py` | Block/cycle detection |
| `schema_writer.py` | JSON output |
| `pipeline.py` | Orchestrator — the only cross-component import |

## Usage

```bash
python -m src.discovery.pipeline --pdf path/to/file.pdf --output schema.json
```

## Dependencies

- `pikepdf >= 9.0`
- Python >= 3.11
- No ML libraries — uses Jaccard distance on structural signatures, not k-means

## Future Expansion

The `strategy` field in TypeDiscoveryResult documents the grouping method.
To upgrade from bitmap hashing to k-means or multimodal embeddings, swap
`type_discoverer.py` without changing any other component.

## Tested On

| PDF | Result |
|-----|--------|
| `data/sample/1-page-each.pdf` | 3 types, correct |
| `data/sample/1000-page-each.pdf` | 3 types, correct |
| `data/real/*Network-Audit*.pdf` (3 files) | Text extraction confirmed — fingerprint pending |
| `data/real/*Audit*.pdf` + `SharedNetworks*.pdf` (4 files) | Text extraction blocked — hex strings with unresolved font encoding — deferred to PdfPig |
