# ADR-006: Pipeline Architecture

- **Date:** 2026-05-19
- **Status:** Accepted

## Context and Problem Statement

The reconstruction pipeline has 5 logical stages: page classification,
text extraction, row assembly, cross-page stitching, and parquet
writing. These can be composed as a monolithic function or as a
loosely coupled pipeline of independent components.

## Decision Drivers

- Each component should be independently testable
- Components should be replaceable without affecting others
- Must support streaming (IAsyncEnumerable) to bound memory
- Must support parallel workers that don't share state

## Architecture Decision

**Streaming pipeline with loose coupling via IAsyncEnumerable<T>
interfaces. No component imports from another.**

```
 schema.json
     │
     ▼
[Page Classifier] → SetLabel
     │
     ▼
[Text Extractor]  → IAsyncEnumerable<Word>
     │
     ▼
[Row Assembler]   → IAsyncEnumerable<Row>
     │
     ▼
[Page Stitcher]   → IAsyncEnumerable<StitchedRow>
     │
     ▼
[Parquet Writer]  → part-*.parquet files
```

Each component consumes its input interface and produces its output
interface. The interfaces are plain data types (records/structs), not
abstractions of the component. Replacement means swapping the
component, not implementing an interface.

## Alternatives Considered

| Alternative | Assessment |
|-------------|------------|
| **Monolithic `ProcessPage()` function** | Simplest to write. Hardest to test, debug, or extend. Adding a new output format requires modifying the monolith. Adding a new column requires modifying the monolith. Rejected for maintainability. |
| **DI/IoC container with injected interfaces** | Adds ceremony (interface declarations, registration, resolution) without benefit. The components are stateless — no shared configuration, no lifecycle management. `new Extractor(config).Process(pages)` is clearer than `container.Resolve<IExtractor>()`. |
| **Actor model (Akka.NET, Orleans)** | Over-engineered. Workers are independent processes — they don't message each other. The OS process boundary is sufficient isolation. |
| **TPL Dataflow `TransformBlock` chain** | Good fit for in-process pipelining. Provides backpressure and parallelism. But multi-process workers already achieve parallelism. Within a worker, sequential processing is simpler and I/O-bound. |

## Consequences

**Positive:**
- Each component is a standalone class with one public method
- Testing: mock the input `IAsyncEnumerable`, assert the output
- Replacement: swap PdfPig for a custom tokenizer by changing one class
- The stitcher doesn't know about PdfPig. The writer doesn't know about the stitcher.

**Negative:**
- More files (5 classes instead of 1)
- `IAsyncEnumerable` chain has slight allocation overhead per item vs a monolithic loop
