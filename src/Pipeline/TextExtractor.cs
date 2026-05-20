using BirdUp.Models;
using Microsoft.Extensions.Logging;
using UglyToad.PdfPig.Content;

namespace BirdUp.Pipeline;

public class TextExtractor : ITextExtractor
{
    private readonly ILogger<TextExtractor> _logger;

    public TextExtractor(ILogger<TextExtractor> logger)
    {
        _logger = logger;
    }

    public IReadOnlyList<ExtractedWord> ExtractWords(Page page, int pageNumber)
    {
        try
        {
            var words = page.GetWords();
            var result = new List<ExtractedWord>();
            foreach (var w in words)
            {
                if (string.IsNullOrEmpty(w.Text))
                {
                    _logger.LogWarning("Skipping word with empty text on page {PageNumber}", pageNumber);
                    continue;
                }
                if (w.BoundingBox.Width == 0 || w.BoundingBox.Height == 0)
                {
                    _logger.LogWarning("Word has zero-area bounding box on page {PageNumber}: '{Text}'", pageNumber, w.Text);
                }
                result.Add(MapWord(w.Text, w.BoundingBox.Left, w.BoundingBox.Top,
                    w.BoundingBox.Width, w.BoundingBox.Height, pageNumber));
            }
            return result;
        }
        catch (Exception ex)
        {
            _logger.LogWarning(ex, "Failed to extract words from page {PageNumber}", pageNumber);
            return Array.Empty<ExtractedWord>();
        }
    }

    internal static ExtractedWord MapWord(string text, double x, double y, double width, double height, int pageNumber)
    {
        return new ExtractedWord(pageNumber, x, y, width, height, text);
    }
}
