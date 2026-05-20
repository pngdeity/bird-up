using System.Text.RegularExpressions;
using BirdUp.Models;
using UglyToad.PdfPig.Content;

namespace BirdUp.Pipeline;

public partial class PageClassifier : IPageClassifier
{
    [GeneratedRegex(@"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")]
    private static partial Regex UuidPattern();

    [GeneratedRegex(@"^\d{2}/\d{2}/\d{4}")]
    private static partial Regex DatePattern();

    public PageClassification Classify(Page page, int pageNumber)
    {
        try
        {
            var first = page.GetWords().FirstOrDefault();
            if (first is null)
                return new PageClassification(pageNumber, PageClass.Unknown, null);

            return ClassifyWord(first.Text, first.BoundingBox.Left, pageNumber);
        }
        catch
        {
            return new PageClassification(pageNumber, PageClass.Unknown, null);
        }
    }

    internal static PageClassification ClassifyWord(string? text, double left, int pageNumber)
    {
        var trimmed = text?.TrimStart();
        if (string.IsNullOrEmpty(trimmed))
            return new PageClassification(pageNumber, PageClass.Unknown, null);

        if (UuidPattern().IsMatch(trimmed))
            return new PageClassification(pageNumber, PageClass.A, trimmed);

        if (DatePattern().IsMatch(trimmed))
        {
            return left > 150.0
                ? new PageClassification(pageNumber, PageClass.C, trimmed)
                : new PageClassification(pageNumber, PageClass.B, trimmed);
        }

        if (trimmed == "***")
            return new PageClassification(pageNumber, PageClass.C, trimmed);

        return new PageClassification(pageNumber, PageClass.Unknown, trimmed);
    }
}
