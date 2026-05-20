# TDD-002: Text Extractor

## Objective

Extract all `(x, y, text)` tuples from a page's content stream via
PdfPig. Produce a flat, ordered list of annotated words per page.

## Design Note: PDF Text Positioning Operators

PdfPig's `GetWords()` abstracts all PDF text positioning operators
(`Tm`, `Td`, `TD`, `T*`, `'`, `"`) into final word coordinates. The
Python prototype (`src/extract.py:31-80`) explicitly tracks the text
line matrix (TLM) across these operators for debugging. PdfPig does
this internally.

If PdfPig produces unexpected word positions, the reference
implementation for verifying correct text-matrix accumulation is the
Python prototype's matrix-tracking logic. A cross-validation test
comparing PdfPig output against `pdftotext -bbox-layout` on known
multiline pages serves as the regression check.

If PdfPig is ever replaced with a custom tokenizer (ADR-003 fallback),
the TLM tracking logic from the Python prototype must be ported to
the replacement.

## Non-Goals

- Does not classify pages (see TDD-001)
- Does not group words into rows or columns (see TDD-003)
- Does not handle multiline cells (see TDD-003)
- Does not validate column content

## Interface Contract

```
Input:  PdfPage page, int pageNumber
Output: IReadOnlyList<ExtractedWord>
```

**Types:**

```csharp
public record ExtractedWord(
    int PageNumber,
    double X,          // left edge (x0 from PdfPig)
    double Y,          // top edge (in PDF coordinate space, origin bottom-left)
    double Width,      // word width
    double Height,     // word height
    string Text
);

public interface ITextExtractor
{
    IReadOnlyList<ExtractedWord> ExtractWords(PdfPage page, int pageNumber);
}
```

**Invariants:**
- `Text` must not be null or empty
- `PageNumber` must match the input
- Words must be ordered by Y (descending), then X (ascending) — this is PdfPig's default order

## Execution Logic

```
1. Call page.GetWords()
2. For each Word w in result:
   a. Create ExtractedWord with:
      - PageNumber = pageNumber
      - X = w.BoundingBox.Left
      - Y = w.BoundingBox.Top
      - Width = w.BoundingBox.Width
      - Height = w.BoundingBox.Height
      - Text = w.Text
3. Return the list (already ordered by PdfPig)
```

**Performance target:** PdfPig's native speed. No additional overhead beyond struct allocation.

## Failure Modes and Resilience

| Failure | Detection | Response |
|---------|-----------|----------|
| PdfPig throws on malformed content stream | Catch exception | Log page number and exception; return empty list for that page |
| Word has empty text | `string.IsNullOrEmpty(w.Text)` | Skip word; log warning |
| Page has zero words | List is empty | Return empty list; caller handles |
| Word bounding box has zero area | `Width == 0 || Height == 0` | Include word but log warning (may be invisible text) |

## Testing Strategy

**Unit:**
- Mock PdfPig `Word` list → verify all fields mapped correctly
- Empty word list → returns empty list
- Single word → returns list with one `ExtractedWord`

**Integration:**
- Extract page 1 of sample PDF → compare word count and text values against PoC reference
- Extract page 1002 (Set B, multiline cells) → verify 88 words extracted
- Extract page 2003 (Set C, search types) → verify 48 words extracted
- Verify byte-identical output on two consecutive runs

**Cross-validation:**
- Run `pdftotext -bbox-layout` on same pages
- Compare word text values and positions
- All words must agree within 1pt position tolerance
