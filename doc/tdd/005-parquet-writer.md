# TDD-005: Parquet Writer

## Objective

Write stitched rows to Apache Parquet files using streaming, batched
writes. Never hold more than `batchSize` rows in memory. Produce
partitioned output files with embedded schema.

## Non-Goals

- Does not stitch rows (see TDD-004)
- Does not assemble rows (see TDD-003)
- Does not validate column content beyond type coercion
- Does not handle post-extraction consolidation

## Interface Contract

```
Input:  IAsyncEnumerable<StitchedRow> rows, int batchSize, string outputDir
Output: List<string> filePaths (one per batch)
```

**Types:**

```csharp
public record WriterConfig(
    string OutputDirectory,
    int BatchSize = 100_000,
    string Compression = "Snappy",
    string FilePrefix = "part"
);

public record WriterProgress(
    long RowsWritten,
    int FilesWritten,
    string? CurrentFile
);

public interface IParquetWriter
{
    IAsyncEnumerable<WriterProgress> WriteAsync(
        IAsyncEnumerable<StitchedRow> rows,
        WriterConfig config,
        CancellationToken cancellationToken = default);
}
```

**Invariants:**
- Each output file contains exactly `BatchSize` rows (except possibly the last file)
- Files are named `{FilePrefix}-{fileIndex:D7}.parquet`
- Schema is embedded in each file's metadata
- All files for a batch must be atomically complete (write to temp, rename on close)

## Execution Logic

```
1. Build Parquet schema from StitchedRow cell keys:
   a. Map C# types to Parquet types:
      - string → UTF-8 (STRING)
      - int → INT32
      - long → INT64
      - double → DOUBLE
      - bool → BOOLEAN
   b. All columns are nullable
2. Open first output file: {outputDir}/part-0000000.parquet
3. For each StitchedRow in rows:
   a. Coerce cell values to Parquet-compatible types:
      - null → null
      - empty string → null (treat empty as null for compression)
   b. Write row to ParquetWriter
   c. Increment rowsWritten, fileRowsWritten
   d. If fileRowsWritten >= BatchSize:
      i. Close current file
      ii. Yield WriterProgress
      iii. Open next file: part-{fileIndex:D7}.parquet
4. On completion (or cancellation):
   a. Close current file
   b. Yield final WriterProgress
```

**Atomic writes:** Write to `part-0000000.parquet.tmp`. On close, rename to `part-0000000.parquet`. If process crashes, `.tmp` files are ignored.

**Type coercion rules:**

| Schema Column Type | C# Type | Parquet Type | Coercion |
|-------------------|---------|-------------|----------|
| uuid | string | STRING | As-is |
| text | string | STRING | As-is |
| integer | string | STRING | Attempt `long.Parse()`. If fails, store as string. Log warning. |
| datetime | string | STRING | As-is (parse on read) |
| enum | string | STRING | As-is |
| flag | string | STRING | As-is |

All columns stored as STRING to avoid coercion errors at write time. Type enforcement is a read-side concern.

## Failure Modes and Resilience

| Failure | Detection | Response |
|---------|-----------|----------|
| Output directory not writable | IOException on file open | Throw; caller handles |
| Disk full mid-write | IOException on write | Throw; caller handles. Partial `.tmp` file left on disk — not consumed. |
| Cancellation requested | `cancellationToken.IsCancellationRequested` | Close current file with partial batch; flush; exit |
| Schema mismatch (column appeared mid-stream) | New column not in initial schema | Log warning; add column to schema; restart current file |

## Testing Strategy

**Unit:**
- 0 rows → produces 1 empty parquet file (or 0 files, configurable)
- 1 row → produces 1 parquet file with 1 row
- `batchSize + 1` rows → produces 2 parquet files
- Null cell values → written as null in parquet
- Cancellation mid-stream → partial file is `.tmp`, not `.parquet`

**Integration:**
- Write 22 stitched rows → 1 parquet file
- Read back with `pandas.read_parquet()` → 22 rows, correct column names
- Read back with `DuckDB` → same row count
- Column types: all STRING (by design for this iteration)
- Verify no `.tmp` files remain after successful completion

**Performance:**
- Write 100K rows → < 5 seconds
- Parquet file size: verify Snappy compression ratio (expect 3-5× for repeated strings)
