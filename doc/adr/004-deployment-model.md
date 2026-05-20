# ADR-004: Deployment Model

- **Date:** 2026-05-19
- **Status:** Accepted

## Context and Problem Statement

The pipeline must process a single 300GB PDF file containing 1.7B pages.
Processing must be parallelized to meet time constraints. Options range
from single-machine multi-process to fully distributed (message queue +
object storage + multiple machines).

## Decision Drivers

- Input is a single file — not a shardable dataset
- Single machine can mmap the file; distributed workers would need to download chunks
- Time budget: days to weeks, not hours
- Operational simplicity valued over horizontal scalability
- Must support checkpointing and fault tolerance

## Architecture Decision

**Single machine, multi-process workers. Each worker processes a
non-overlapping page range via OS file sharing. Coordination via
filesystem.**

The master process determines N non-overlapping page ranges aligned to
set boundaries. Each worker is an independent OS process that reads
from the same `mmap`'d file, processes its page range, and writes its
own output partition. Workers coordinate via checkpoint files on the
local filesystem. No network communication required.

## Alternatives Considered

| Alternative | Assessment |
|-------------|------------|
| **Distributed (workers across machines)** | Requires splitting the 300GB file or accessing it via shared storage (NFS, S3). Network I/O dominates. Coordination requires a message queue or leader election. Over-engineered for a single-file input. |
| **Single-machine, single-process, single-threaded** | Simplest model. No coordination needed. Throughput limited to one core. For 1.7B pages at 200 pages/sec, runtime exceeds 98 days. Unacceptable. |
| **Single-machine, single-process, multi-threaded** | Avoids process-spawning overhead. ThreadPool processes pages in parallel. Risk: PdfPig is not documented as thread-safe. One thread's PdfPig state corruption could cascade. |
| **GPU-accelerated (Marker, MinerU)** | These tools use GPU for layout detection models. The extracted text is identical to CPU extraction. The GPU is needed for table structure detection, which we've already solved via config-based x-position mapping. No benefit. |

**Why multi-process over multi-threaded:** Each worker gets its own
`PdfDocument` instance, its own `ParquetWriter`, and its own checkpoint
file. No shared state = no lock contention. Process isolation means
one worker crashing doesn't corrupt another. The OS scheduler handles
CPU allocation.

## Consequences

**Positive:**
- Zero network dependency — pipeline runs on a single machine with local storage
- Process isolation — crash in worker N doesn't affect worker N+1
- Checkpoint-per-worker — granular fault recovery
- `dotnet publish -p:PublishAot=true` produces a single native binary per worker

**Negative:**
- 300GB input must fit on local storage (plus ~300GB output)
- OS file sharing performance depends on the filesystem and page cache
- Master process must compute page ranges; requires one pass over the PDF's page tree or cross-reference table
- Not cloud-scalable — if the time budget shrinks to hours, distributed becomes necessary

## Conditional Consideration: S3 Byte-Range Access

The Python prototype (`src/stream_reader.py`) implements an S3
byte-range reader using HTTP Range headers. If the PDF lives in S3
and the target machine is an EC2 instance, two access patterns exist:

| Pattern | When to Use | Trade-off |
|---------|------------|-----------|
| Copy full file to local EBS | Single run, file fits on attached volume | Simple, one-time transfer cost. Requires 300GB+ EBS gp3 volume. |
| S3 byte-range reads per page | Repeated runs, file too large for EBS, or no EBS volume provisioned | No local copy needed. Higher per-page latency (~50ms per range request). |

If the project transitions to AWS Batch (as suggested by the existing
`terraform/batch.tf`), the S3 byte-range pattern becomes the standard
access method — workers do not have persistent local storage. The
Python prototype's `read_page_content_stream(bucket, key, offset,
length)` pattern maps directly to PdfPig's ability to parse pages
from a `Stream` rather than a file path.

This decision is deferred until the deployment target (single EC2 vs
AWS Batch) is finalized. The ADR-004 primary decision (single-machine)
remains unchanged.
