# ADR-002: Output Format

- **Date:** 2026-05-19
- **Status:** Accepted

## Context and Problem Statement

The pipeline must write reconstructed spreadsheet rows to durable
storage. The output may be consumed by pandas, DuckDB, Spark, Polars,
or a SQL database. The format must support streaming writes (never
holding more than 100K rows in memory), schema embedding, compression,
and compatibility with common data tools.

## Decision Drivers

- Must support streaming, append-only writes
- Must embed schema (column names, types)
- Must compress well (output could be hundreds of GB)
- Must be readable by pandas/DuckDB/Spark without custom tooling
- Must not require a server process
- Library must be a .NET NuGet package

## Architecture Decision

**Use Apache Parquet via Parquet.NET for all output.**

Partitioning at 100K rows per file with Snappy compression. Schema
embedded in file metadata. A post-extraction consolidation step can
merge partitions if the downstream consumer needs larger files.

## Alternatives Considered

| Alternative | Assessment |
|-------------|------------|
| **CSV** | No schema. No compression without external gzip. DateTime/UUID types lost. Quoting/escaping edge cases. Inferior for all metrics except human readability. |
| **JSONL** | Schema per-line overhead. No columnar compression. Slow for numeric data. Only useful for debugging — provide as optional secondary output. |
| **SQLite** | WAL-mode supports concurrent reads. Single file. Schema built-in. Row limit of 2^64. But: SQLite is a database, not a file format. Requires SQL to query. Not natively supported by Spark. |
| **Apache Arrow IPC** | Columnar, zero-copy reads. Poor long-term storage (no compression built into IPC format). Feather is the file variant but less mature than Parquet. |
| **Apache Avro** | Row-based, not columnar. Schema evolution strength not needed here (fixed schema). Larger file size than Parquet for wide tables. |
| **ORC** | Parquet competitor. Better for Hive/Spark, weaker pandas/DuckDB support. Not available as a mature .NET library. |

**Why not CSV:** CSV has no type safety. A date field in CSV is a
string — the consumer must re-parse and re-validate. Parquet embeds
the type system. A UUID column in Parquet can be stored as a
fixed-length binary (16 bytes vs 36 bytes as text).

## Consequences

**Positive:**
- Columnar compression: repeated values (search types, agency codes) compress to near-zero
- Schema embedded: consumers get column names and types without configuration
- Streaming writes: Parquet.NET `ParquetWriter` accepts row-by-row writes
- Broad tool support: pandas `read_parquet()`, DuckDB `read_parquet()`, Spark `spark.read.parquet()`

**Negative:**
- Parquet.NET is less battle-tested than the Java/C++ Parquet implementations
- 100K-row files produce many files (680K for full 300GB); consolidation step may be needed for Spark consumers
- Snappy compression is fast but Zstd would be smaller; Snappy chosen for write speed during extraction (re-compress later if needed)
