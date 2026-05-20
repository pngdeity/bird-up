# TDD-001: Page Classifier

## Objective

Classify every page in the PDF into Set A, B, or C by inspecting only
the first text word on the page. No full content stream parsing.

## Non-Goals

- Does not parse the full content stream
- Does not extract text values — classification only
- Does not validate column positions

## Design Note: Cycle Period Detection

Adopted from the Python prototype `src/discover.py:detect_cycle_period()`.
After all pages are classified, a separate validation pass detects the
actual page cycle period from the classified sequence. This validates
the configured period (e.g., 3 for A→B→C) against observed data.

If the detected period differs from the configured period, a warning
is emitted. If no consistent cycle is detected (period = 0), a fatal
error halts the pipeline — the set structure assumptions are violated.

This is strictly a runtime validation, not a classification input.
Classification uses only the word pattern. Cycle detection catches
structural surprises (e.g., a 4-set cycle in the real PDF) before
extraction proceeds.

Similarly, contiguous block detection (`src/discover.py:
detect_contiguous_blocks()`) identifies the page ranges of each set
type without assuming fixed offsets. This is used by the pre-flight
validator (TDD-006) to confirm or correct expected set boundaries.

## Interface Contract

```
Input:  PdfPage page         // PdfPig page object
Output: PageClass enum        // A | B | C | Unknown
```

**Types:**

```csharp
public enum PageClass { A, B, C, Unknown }

public record PageClassification(int PageNumber, PageClass Class, string? FirstWord);

public interface IPageClassifier
{
    PageClassification Classify(PdfPage page, int pageNumber);
}
```

**Cycle detector types:**

```csharp
public record CycleValidationResult(
    int ConfiguredPeriod,
    int DetectedPeriod,
    bool PeriodMatches,
    List<SetBoundary> DetectedBoundaries
);

public record SetBoundary(int StartPage, int EndPage, PageClass SetType);

public interface ICycleValidator
{
    CycleValidationResult Validate(IReadOnlyList<PageClassification> classifications);
}
```

**Invariants:**
- `FirstWord` must be non-null for `A`, `B`, `C`; may be null for `Unknown`
- Classification must be deterministic (same page → same class)
- `CycleValidator` must not modify classifications — read-only validation pass

## Execution Logic

```
1. Get first word from page via PdfPig Page.GetWords()
2. If word is null or empty → return Unknown
3. Strip leading whitespace from word.Text
4. Match against patterns (in order):
   a. UUID pattern: ^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$
      → return A
   b. Date pattern: ^\d{2}/\d{2}/\d{4}
      → return B
   c. Star marker or date at x≈156:
      word.Text == "***" OR (word.Text matches date pattern AND word.BoundingBox.Left > 150)
      → return C
5. No pattern matched → return Unknown
```

**Performance target:** <100μs per page (regex match on first word only).

## Failure Modes and Resilience

| Failure | Detection | Response |
|---------|-----------|----------|
| Page has zero words | `GetWords()` returns empty | Classify as `Unknown`; log page number |
| First word is ambiguous (matches multiple patterns) | Check order: UUID wins over date wins over star | Log warning with ambiguous page |
| PdfPig throws on corrupted page | Catch `PdfDocumentException` | Classify as `Unknown`; log; continue |
| Set cycle broken (A after A, or C before B) | `CycleValidator.Validate()` detects period mismatch | Log error; caller decides to halt or skip |
| No consistent cycle detected | `DetectedPeriod == 0` | Fatal error; pipeline halts |
| Detected cycle period differs from config | `DetectedPeriod != ConfiguredPeriod` | Warning; pipeline continues with detected period |
| Detected boundaries differ from config | `DetectedBoundaries` don't match expected offsets | Warning logged; pre-flight uses detected boundaries |

## Testing Strategy

**Unit:**
- UUID string → `Classify()` returns A
- Date string ("12/22/2024") at x=52.8 → B
- Date string at x=156.1 → C
- `"***"` at x=52.8 → C
- Empty string → Unknown
- Garbage string ("XYZ123") at x=100 → Unknown

**Integration:**
- Classify all 3,003 pages of sample PDF
- Verify: 1,001 A, 1,001 B, 1,001 C
- Verify: Set boundaries at pages 1001→1002 and 2002→2003
- Verify: no Unknown classifications

**Cycle detection:**
- Feed A→B→C→A→B→C... (period 3) → `DetectedPeriod=3`, `PeriodMatches=true`
- Feed A→B→A→B... (period 2) → `DetectedPeriod=2`, `PeriodMatches=false` (warn)
- Feed A→A→A→B→B→B→C→C→C (contiguous blocks) → detects three contiguous blocks
- Feed random sequence → `DetectedPeriod=0` (fatal)
- Feed all same → `DetectedPeriod=1`, warns about degenerate cycle
