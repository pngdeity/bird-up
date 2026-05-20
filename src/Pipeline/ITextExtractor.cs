using BirdUp.Models;
using UglyToad.PdfPig.Content;

namespace BirdUp.Pipeline;

public interface ITextExtractor
{
    IReadOnlyList<ExtractedWord> ExtractWords(Page page, int pageNumber);
}
