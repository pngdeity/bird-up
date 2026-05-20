# TDD-006: Pre-flight Validator

## Objective

Before committing to full extraction, sample the real 300GB PDF at
logarithmically distributed page positions. Verify that the column
schema matches the real data. Produce a report with go/no-go
recommendation and a proposed corrected schema.

## Non-Goals

- Does not extract full data
- Does not modify the schema config
- Does not write output parquet files
- Does not run invariants on full data

## Interface Contract

```
Input:  string pdfPath, string schemaPath, int sampleCount
Output: PreflightReport
```

**Types:**

```csharp
public record SampleSite(
    int PageNumber,
    PageClass DetectedClass,
    PageClass ExpectedClass,
    bool ClassMatch,
    Dictionary<string, double> ActualXPositions,  // column name → actual x
    Dictionary<string, double> ConfiguredXPositions, // column name → configured x
    Dictionary<string, double> Offsets,              // column name → delta
    string? FirstWord
);

public enum PreflightVerdict { Go, NoGo, NeedsReview }

public record PreflightReport(
    string PdfPath,
    int TotalPages,
    int PagesSampled,
    List<SampleSite> Samples,
    PreflightVerdict Verdict,
    string Reason,
    double? GlobalOffset,                       // if uniform across all columns
    string? ProposedSchemaPath,                 // path to schema_proposed.json
    List<SetBoundary> DetectedBoundaries,       // contiguous block boundaries detected from sample
    bool BoundariesMatchConfig,                  // true if detected == configured
    List<string> Warnings
);

public interface IPreflightValidator
{
    Task<PreflightReport> ValidateAsync(
        string pdfPath,
        string schemaPath,
        int sampleCount = 20,
        CancellationToken cancellationToken = default);
}
```

## Execution Logic

```
1. Load schema from schemaPath
2. Open PDF at pdfPath (read-only)
3. Determine sample sites:
   a. totalPages = PDF page count
   b. samplePages = logarithmically spaced indices from 1 to totalPages
      (e.g., 1, 10, 100, 1K, 10K, 100K, 1M, 10M, 100M, 1B, totalPages)
   c. For each samplePage, also sample samplePage+1 and samplePage+2
      (to capture complete set triplets)
4. For each samplePage:
   a. Seek to page via PdfPig
   b. Classify page using PageClassifier (TDD-001)
   c. Extract words using TextExtractor (TDD-002)
   d. Cluster words by x-position:
      For each column in schema, check if text exists at configured x-range.
      Measure actual x-position of matching words.
   e. Compute per-column offset: actual_x - configured_x
   f. Record findings in SampleSite
5. Aggregate results:
   a. Verify set cycle: pages must follow A, B, C, A, B, C, ...
   b. Compute global offset: if all columns have same delta → GlobalOffset = mean(delta)
   c. Classify drift:
      - All columns same delta → uniform
      - Some columns different delta → non-uniform
      - Column missing (no text at configured x) → structural
   d. Determine verdict:
      - All pages match expected class, offsets within tolerance (3pt) → Go
      - Uniform drift detected → NeedsReview (apply offset)
      - Non-uniform drift → NeedsReview (manual review)
      - Missing columns or unknown page types → NoGo
   e. Detect contiguous block boundaries from the classified page sequence
      (adopted from Python src/discover.py:detect_contiguous_blocks):
      - Walk the classified pages in order
      - Identify runs of consecutive same-type pages
      - Record each run as a SetBoundary (StartPage, EndPage, SetType)
   f. Compare detected boundaries against configured expected page ranges
      from schema. Set BoundariesMatchConfig = true if they agree within
      tolerance (±3 pages at boundary transitions).
6. Write proposed schema if NeedsReview:
   a. Generate schema_proposed.json with corrected x-positions
   b. Set ProposedSchemaPath
7. Return PreflightReport
```

**Page seeking for large PDFs:** PdfPig supports seeking to arbitrary
pages via the cross-reference table. For a 300GB PDF, the XREF table
may be large. If seeking is too slow, fall back to sequential scan
with `pageIndex++` until the target page is reached (acceptable for
20 sample sites).

## Failure Modes and Resilience

| Failure | Detection | Response |
|---------|-----------|----------|
| PDF not found or unreadable | PdfPig open fails | Throw with path details |
| Schema JSON invalid | JSON parse fails | Throw with parse error location |
| Page seek beyond PDF length | Page index > totalPages | Clamp to last page; log warning |
| Sampled page has no words | GetWords() returns empty | Record as empty; include in report |
| 50%+ samples are Unknown | Classifier returns Unknown repeatedly | Set verdict to NoGo; recommend resurvey |
| Detected boundaries don't match config | `BoundariesMatchConfig == false` | Log warning; include both detected and configured in report |
| No consistent cycle detected from samples | CycleValidator returns `DetectedPeriod == 0` | Set verdict to NoGo; recommend resurvey |

## Testing Strategy

**Unit:**
- Schema with uniform offset → NeedsReview, global offset computed
- Schema with no drift → Go
- Schema with missing column → NoGo
- Empty PDF → reports 0 pages

**Integration:**
- Run on sample PDF (3,003 pages) → should report Go (schema derived from this data)
- Run with deliberately wrong schema → should report NeedsReview or NoGo
- Verify `schema_proposed.json` is written when NeedsReview
- Verify proposed schema, when applied, produces Go on re-run
- Verify `DetectedBoundaries` matches configured [1-1001 A, 1002-2002 B, 2003-3003 C]
- Verify `BoundariesMatchConfig == true` for matching data
- Shift boundaries by 1 page in config → `BoundariesMatchConfig == false`, warning logged

**End-to-end:**
- Pre-flight → human promotes schema → extraction → invariants pass
