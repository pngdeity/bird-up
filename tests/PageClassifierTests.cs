using BirdUp.Models;
using BirdUp.Pipeline;

namespace BirdUp.Tests;

public class PageClassifierTests
{
    [Fact]
    public void ClassifyWord_Uuid_ReturnsA()
    {
        var result = PageClassifier.ClassifyWord(
            "550e8400-e29b-41d4-a716-446655440000", left: 0, pageNumber: 1);

        Assert.Equal(PageClass.A, result.Class);
        Assert.Equal(1, result.PageNumber);
        Assert.NotNull(result.FirstWord);
    }

    [Fact]
    public void ClassifyWord_DateAtX52_8_ReturnsB()
    {
        var result = PageClassifier.ClassifyWord(
            "12/22/2024", left: 52.8, pageNumber: 2);

        Assert.Equal(PageClass.B, result.Class);
    }

    [Fact]
    public void ClassifyWord_DateAtX156_1_ReturnsC()
    {
        var result = PageClassifier.ClassifyWord(
            "12/22/2024", left: 156.1, pageNumber: 3);

        Assert.Equal(PageClass.C, result.Class);
    }

    [Fact]
    public void ClassifyWord_StarMarkerAtX52_8_ReturnsC()
    {
        var result = PageClassifier.ClassifyWord(
            "***", left: 52.8, pageNumber: 4);

        Assert.Equal(PageClass.C, result.Class);
    }

    [Fact]
    public void ClassifyWord_EmptyString_ReturnsUnknown()
    {
        var result = PageClassifier.ClassifyWord(
            "", left: 0, pageNumber: 5);

        Assert.Equal(PageClass.Unknown, result.Class);
        Assert.Null(result.FirstWord);
    }

    [Fact]
    public void ClassifyWord_NullText_ReturnsUnknown()
    {
        var result = PageClassifier.ClassifyWord(
            null, left: 0, pageNumber: 6);

        Assert.Equal(PageClass.Unknown, result.Class);
        Assert.Null(result.FirstWord);
    }

    [Fact]
    public void ClassifyWord_GarbageString_ReturnsUnknown()
    {
        var result = PageClassifier.ClassifyWord(
            "XYZ123", left: 100, pageNumber: 7);

        Assert.Equal(PageClass.Unknown, result.Class);
        Assert.NotNull(result.FirstWord);
    }

    [Fact]
    public void ClassifyWord_UuidTakesPriorityOverDate()
    {
        var uuidLikeDate = "12345678-abcd-1234-abcd-123456789012";
        var result = PageClassifier.ClassifyWord(
            uuidLikeDate, left: 50, pageNumber: 8);

        Assert.Equal(PageClass.A, result.Class);
    }

    [Fact]
    public void ClassifyWord_LeadingWhitespace_IsStripped()
    {
        var result = PageClassifier.ClassifyWord(
            "   12/22/2024", left: 50, pageNumber: 9);

        Assert.Equal(PageClass.B, result.Class);
    }

    [Fact]
    public void ClassifyWord_WhitespaceOnly_ReturnsUnknown()
    {
        var result = PageClassifier.ClassifyWord(
            "   ", left: 0, pageNumber: 10);

        Assert.Equal(PageClass.Unknown, result.Class);
        Assert.Null(result.FirstWord);
    }
}
