# TDD-004: Page Stitcher

## Objective

Combine rows from Set A, B, and C pages into complete logical rows.
Each logical row spans 3 physical pages (one from each set). Pairing
is by row index within corresponding pages.

## Non-Goals

- Does not extract text (see TDD-002)
- Does not assemble rows (see TDD-003)
- Does not classify pages (see TDD-001)
- Does not write output (see TDD-005)

## Interface Contract

```
Input:  IAsyncEnumerable<AssembledRow> allRows, int cycleSize = 3
Output: IAsyncEnumerable<StitchedRow>
```

**Types:**

```csharp
public record StitchedRow(
    long RowIndex,                    // global sequential index
    Dictionary<string, string?> Cells,// merged from all 3 sets
    int SetAPage, int SetBPage, int SetCPage,
    int SetARowIndex, int SetBRowIndex, int SetCRowIndex
);

public interface IPageStitcher
{
    IAsyncEnumerable<StitchedRow> Stitch(
        IAsyncEnumerable<AssembledRow> rows,
        int cycleSize = 3);
}
```

**Invariants:**
- A StitchedRow must have cell values from exactly one Set A, one Set B, and one Set C row
- The three source rows must have the same row index within their respective pages
- `RowIndex` must be sequential, starting from 0 or configurable offset

## Execution Logic

```
1. Buffer rows into groups by (pageSet, pageIndexWithinSet):
   a. pageSet 0 = Set A, pageSet 1 = Set B, pageSet 2 = Set C
   b. This naturally groups every cycleSize pages into one logical group
2. For each logical group (3 pages with same index within their set):
   a. rows_a = rows from Set A page at this index
   b. rows_b = rows from Set B page at this index
   c. rows_c = rows from Set C page at this index
3. Validate and constrain row counts (adopted from Python align.py:merge_row_triplets):
   a. min_count = min(rows_a.Count, rows_b.Count, rows_c.Count)
   b. If counts are not all equal:
      log warning with triple (page_a, page_b, page_c) and counts (ca, cb, cc),
      include "merging first {min_count} rows"
   c. Proceed with first min_count rows from each set
   d. Do NOT skip the group — preserve partial data
4. For i from 0 to min_count - 1:
   a. Merge cells: cells = {rows_a[i].Cells ∪ rows_b[i].Cells ∪ rows_c[i].Cells}
   b. If any cell key appears in multiple sets, prefer first defined (deduplicate)
   c. Yield StitchedRow with merged cells and source tracking
```

**Memory bound:** Buffer at most 1 cycle worth of rows (3 × 22 = 66 rows per cycle). Constant memory regardless of PDF size.

## Failure Modes and Resilience

| Failure | Detection | Response |
|---------|-----------|----------|
| Row count mismatch across sets | `rows_a.Count != rows_b.Count` or `!= rows_c.Count` | Use `min(rows_a, rows_b, rows_c)`; log warning with counts; continue merging partial data |
| Missing set (no rows for one page in cycle) | Group has < cycleSize pages with rows | That set's rows are empty; `min_count = 0`; log warning; skip group |
| Page set out of order (A, A, B) | Set labels don't follow A→B→C cycle | Log fatal error; skip group; increment anomaly counter |
| Duplicate cell keys across sets | Same column name appears in multiple sets | Use first non-null value; log warning |
| Row count mismatch with `min_count > 0` but set fully empty | One set entirely missing rows for that page | min_count = 0, no rows yielded; log warning with missing set identification |

## Testing Strategy

**Unit:**
- 3 sets × 22 rows each → 22 StitchedRows
- Row count mismatch (22, 21, 22) → 21 StitchedRows (min_len), logged warning. NOT skipped.
- Row count mismatch (22, 0, 22) → 0 StitchedRows (min_len=0), logged warning
- Missing set (only A and B) → min_count=0, group skipped
- Empty input → empty output

**Integration:**
- Stitch first 22 rows from sample PDF → verify against PoC reference
- Verify `SetAPage=1, SetBPage=1002, SetCPage=2003` for first group
- Verify global RowIndex is sequential across multiple groups

**Invariant:**
- `total_stitched_rows == total_set_A_rows == total_set_B_rows == total_set_C_rows`
