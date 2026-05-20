# TDD-003: Row Assembler

## Objective

Group extracted words into rows according to the schema configuration.
Assign each word to a column based on its x-position. Group words at
the same y-level into a single row. Merge multiline cells.

## Non-Goals

- Does not stitch rows across page sets (see TDD-004)
- Does not classify pages (see TDD-001)
- Does not write output (see TDD-005)

## Interface Contract

```
Input:  IReadOnlyList<ExtractedWord> words, PageClass pageClass, ColumnSchema[] columns
Output: IReadOnlyList<AssembledRow>
```

**Types:**

```csharp
public record ColumnSchema(
    string Name,
    double XMin, double XMax,
    string DataType,           // "uuid" | "text" | "integer" | "datetime" | "enum" | "flag"
    bool Multiline = false,
    int? BlockCount = null,    // for multiline: number of text blocks per cell
    string? JoinSeparator = null // for multiline: separator when joining blocks
);

public record AssembledRow(
    int PageNumber,
    int RowIndex,              // 0-based index within page
    double YPosition,          // top y of the row
    Dictionary<string, string?> Cells // column name → value
);

public interface IRowAssembler
{
    IReadOnlyList<AssembledRow> AssembleRows(
        IReadOnlyList<ExtractedWord> words,
        PageClass pageClass,
        ColumnSchema[] columns);
}
```

## Execution Logic

```
1. Filter columns: use only columns defined for this pageClass in schema
2. For each word, assign to first column where XMin ≤ word.X ≤ XMax:
   a. If assigned → add to column_buckets[column.Name].Add(word)
   b. If no column matches → add to unassigned_words
3. For each column:
   a. Sort words by Y (descending)
   b. If column is Multiline:
      i. Group consecutive words by block_count (every N words = 1 cell)
      ii. Concatenate text with JoinSeparator
   c. If column is not Multiline:
      i. Each word is one cell
4. Determine row count: for Set A and C, count unique Y values in primary column.
   For Set B, count = total_time_frame_blocks / block_count.
5. Assemble rows: for each row index i:
   a. Get cell value from each column at row i
   b. If column has no value at row i, set to null
   c. Create AssembledRow with all column values
6. Log unassigned_words count. If > 5% of total words, log warning.
```

**Y-grouping threshold:** Words at |y1 - y2| < 1.0pt are considered same row.

## Failure Modes and Resilience

| Failure | Detection | Response |
|---------|-----------|----------|
| Word doesn't match any column x-range | Word not in any column_bucket | Add to unassigned; log warning if >5% unassigned |
| Multiline block count mismatch | `words_in_column % block_count != 0` | Log error; attempt floor division; flag page |
| No words found for required column | Column bucket is empty for a row | Set cell value to null; continue |
| Column has more words than rows | More words than expected row count | Log warning; truncate extra words |

## Testing Strategy

**Unit:**
- 3 words at same Y, different X → 1 row with 3 columns
- 3 words at different Y, same X → 3 rows with 1 column each
- Multiline: 6 words at same X, alternating Y (3 groups of 2) with BlockCount=2 → 3 cells
- Word outside all column x-ranges → unassigned

**Integration:**
- Assemble page 1 (Set A, 22 rows) → 22 rows, columns: incident_id, agency_name, agency_code
- Assemble page 1002 (Set B, 22 rows) → 22 rows, columns: time_frame (3-part merged), reason_text
- Assemble page 2003 (Set C, 22 rows) → 22 rows, columns: filter_flag, search_time, search_type
- Verify against PoC reference output for first 20 rows
- Verify row counts per page: 22 for all pages

**Edge cases:**
- Page with unassigned words at non-standard x-positions → logged, rows still assembled
- Page where agency_name is blank → cell is null, row still produced
