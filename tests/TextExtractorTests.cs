using System.Text;
using BirdUp.Models;
using BirdUp.Pipeline;
using Microsoft.Extensions.Logging.Abstractions;
using UglyToad.PdfPig;

namespace BirdUp.Tests;

public class TextExtractorTests
{
    private static TextExtractor CreateExtractor() => new(NullLogger<TextExtractor>.Instance);

    [Fact]
    public void MapWord_MapsAllFieldsCorrectly()
    {
        var result = TextExtractor.MapWord("Hello", 10.0, 20.0, 100.0, 12.0, 5);

        Assert.Equal(5, result.PageNumber);
        Assert.Equal(10.0, result.X);
        Assert.Equal(20.0, result.Y);
        Assert.Equal(100.0, result.Width);
        Assert.Equal(12.0, result.Height);
        Assert.Equal("Hello", result.Text);
    }

    [Fact]
    public void MapWord_PageNumberMatchesInput()
    {
        var result = TextExtractor.MapWord("Test", 0, 0, 1, 1, 42);

        Assert.Equal(42, result.PageNumber);
    }

    [Fact]
    public void MapWord_PreservesNegativeCoordinates()
    {
        var result = TextExtractor.MapWord("Neg", -5.5, -10.2, 3.1, 4.7, 1);

        Assert.Equal(-5.5, result.X);
        Assert.Equal(-10.2, result.Y);
    }

    [Fact]
    public void ExtractWords_EmptyPage_ReturnsEmptyList()
    {
        var extractor = CreateExtractor();
        var pdf = CreateMinimalPdf(string.Empty, 0, 700);
        using var doc = PdfDocument.Open(pdf);
        var page = doc.GetPage(1);

        var result = extractor.ExtractWords(page, 1);

        Assert.Empty(result);
    }

    [Fact]
    public void ExtractWords_SingleWord_ReturnsOneWord()
    {
        var extractor = CreateExtractor();
        var pdf = CreateMinimalPdf("Hello", 100, 700);
        using var doc = PdfDocument.Open(pdf);
        var page = doc.GetPage(1);

        var result = extractor.ExtractWords(page, 1);

        var word = Assert.Single(result);
        Assert.Equal("Hello", word.Text);
        Assert.Equal(1, word.PageNumber);
    }

    [Fact]
    public void ExtractWords_WordsHaveCorrectOrdering()
    {
        var extractor = CreateExtractor();
        var pdf = CreateTwoLinePdf();
        using var doc = PdfDocument.Open(pdf);
        var page = doc.GetPage(1);

        var result = extractor.ExtractWords(page, 1);

        Assert.True(result.Count >= 2);
        for (int i = 1; i < result.Count; i++)
        {
            var prev = result[i - 1];
            var curr = result[i];
            Assert.True(curr.Y < prev.Y || (curr.Y == prev.Y && curr.X >= prev.X),
                $"Words out of order at index {i}: prev=({prev.X},{prev.Y}), curr=({curr.X},{curr.Y})");
        }
    }

    [Fact]
    public void ExtractWords_PageNumberPropagates()
    {
        var extractor = CreateExtractor();
        var pdf = CreateMinimalPdf("Test", 100, 700);
        using var doc = PdfDocument.Open(pdf);
        var page = doc.GetPage(1);

        var result = extractor.ExtractWords(page, 99);

        Assert.All(result, w => Assert.Equal(99, w.PageNumber));
    }

    private static byte[] CreateMinimalPdf(string text, double x, double y)
    {
        if (string.IsNullOrEmpty(text))
            return CreateEmptyPdf();

        var content = $"BT /F1 12 Tf {x} {y} Td ({text}) Tj ET";
        return BuildPdf(content);
    }

    private static byte[] CreateTwoLinePdf()
    {
        var content = "BT /F1 12 Tf 100 700 Td (First) Tj 200 700 Td (Second) Tj 100 680 Td (Third) Tj ET";
        return BuildPdf(content);
    }

    private static byte[] CreateEmptyPdf()
    {
        return BuildPdf(string.Empty);
    }

    private static byte[] BuildPdf(string contentStreamText)
    {
        var sb = new StringBuilder();
        sb.Append("%PDF-1.4\n");

        long offset1 = sb.Length;
        sb.Append("1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n");

        long offset2 = sb.Length;
        sb.Append("2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n");

        long offset3 = sb.Length;
        sb.Append("3 0 obj<</Type/Page/MediaBox[0 0 612 792]/Parent 2 0 R/Resources<</Font<</F1 4 0 R>>>>/Contents 5 0 R>>endobj\n");

        long offset4 = sb.Length;
        sb.Append("4 0 obj<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>endobj\n");

        long offset5 = sb.Length;
        var contentLen = contentStreamText.Length;
        sb.Append($"5 0 obj<</Length {contentLen}>>stream\n{contentStreamText}\nendstream\nendobj\n");

        long xrefOffset = sb.Length;
        sb.Append("xref\n0 6\n0000000000 65535 f\n");
        sb.Append($"{offset1:D10} 00000 n\n");
        sb.Append($"{offset2:D10} 00000 n\n");
        sb.Append($"{offset3:D10} 00000 n\n");
        sb.Append($"{offset4:D10} 00000 n\n");
        sb.Append($"{offset5:D10} 00000 n\n");
        sb.Append($"trailer<</Size 6/Root 1 0 R>>\nstartxref\n{xrefOffset}\n%%EOF");

        return Encoding.ASCII.GetBytes(sb.ToString());
    }
}
