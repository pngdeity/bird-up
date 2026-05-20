using BirdUp.Models;
using BirdUp.Pipeline;

namespace BirdUp.Tests;

public class CycleValidatorTests
{
    [Fact]
    public void Validate_RepeatingABC_Period3_MatchesConfigured()
    {
        var classifications = Build(PageClass.A, PageClass.B, PageClass.C,
                                    PageClass.A, PageClass.B, PageClass.C);
        var validator = new CycleValidator(3);

        var result = validator.Validate(classifications);

        Assert.Equal(3, result.DetectedPeriod);
        Assert.True(result.PeriodMatches);
    }

    [Fact]
    public void Validate_RepeatingAB_Period2_MismatchesConfigured3()
    {
        var classifications = Build(PageClass.A, PageClass.B,
                                    PageClass.A, PageClass.B);
        var validator = new CycleValidator(3);

        var result = validator.Validate(classifications);

        Assert.Equal(2, result.DetectedPeriod);
        Assert.False(result.PeriodMatches);
    }

    [Fact]
    public void Validate_ContiguousBlocks_DetectsThreeBlocksWithBoundaries()
    {
        var classifications = Build(
            PageClass.A, PageClass.A, PageClass.A,
            PageClass.B, PageClass.B, PageClass.B,
            PageClass.C, PageClass.C, PageClass.C);
        var validator = new CycleValidator(3);

        var result = validator.Validate(classifications);

        Assert.Equal(3, result.DetectedPeriod);
        Assert.True(result.PeriodMatches);
        Assert.Equal(3, result.DetectedBoundaries.Count);
        Assert.Equal(new SetBoundary(1, 3, PageClass.A), result.DetectedBoundaries[0]);
        Assert.Equal(new SetBoundary(4, 6, PageClass.B), result.DetectedBoundaries[1]);
        Assert.Equal(new SetBoundary(7, 9, PageClass.C), result.DetectedBoundaries[2]);
    }

    [Fact]
    public void Validate_RandomSequence_DetectedPeriodZero()
    {
        var classifications = Build(PageClass.A, PageClass.B, PageClass.C,
                                    PageClass.A, PageClass.B, PageClass.A);
        var validator = new CycleValidator(3);

        var result = validator.Validate(classifications);

        Assert.Equal(0, result.DetectedPeriod);
        Assert.False(result.PeriodMatches);
    }

    [Fact]
    public void Validate_AllSame_DegeneratePeriod1()
    {
        var classifications = Build(PageClass.A, PageClass.A, PageClass.A);
        var validator = new CycleValidator(3);

        var result = validator.Validate(classifications);

        Assert.Equal(1, result.DetectedPeriod);
        Assert.False(result.PeriodMatches);
        Assert.Single(result.DetectedBoundaries);
        Assert.Equal(PageClass.A, result.DetectedBoundaries[0].SetType);
    }

    [Fact]
    public void Validate_EmptyInput_DetectedPeriodZero()
    {
        var classifications = Array.Empty<PageClassification>();
        var validator = new CycleValidator(3);

        var result = validator.Validate(classifications);

        Assert.Equal(0, result.DetectedPeriod);
        Assert.False(result.PeriodMatches);
        Assert.Empty(result.DetectedBoundaries);
    }

    [Fact]
    public void Validate_AllUnknown_DetectedPeriodZero()
    {
        var classifications = new[]
        {
            new PageClassification(1, PageClass.Unknown, null),
            new PageClassification(2, PageClass.Unknown, null),
        };
        var validator = new CycleValidator(3);

        var result = validator.Validate(classifications);

        Assert.Equal(0, result.DetectedPeriod);
        Assert.False(result.PeriodMatches);
        Assert.Empty(result.DetectedBoundaries);
    }

    [Fact]
    public void Validate_UnknownInterspersed_SkipsUnknownPages()
    {
        var classifications = new[]
        {
            new PageClassification(1, PageClass.A, "uuid"),
            new PageClassification(2, PageClass.Unknown, null),
            new PageClassification(3, PageClass.B, "01/01/2024"),
            new PageClassification(4, PageClass.Unknown, null),
            new PageClassification(5, PageClass.C, "***"),
            new PageClassification(6, PageClass.A, "uuid2"),
        };
        var validator = new CycleValidator(3);

        var result = validator.Validate(classifications);

        Assert.Equal(3, result.DetectedPeriod);
        Assert.True(result.PeriodMatches);
        Assert.Equal(4, result.DetectedBoundaries.Count);
    }

    [Fact]
    public void Validate_SingleBlock_MatchesConfigured()
    {
        var classifications = Build(PageClass.A);
        var validator = new CycleValidator(1);

        var result = validator.Validate(classifications);

        Assert.Equal(1, result.DetectedPeriod);
        Assert.True(result.PeriodMatches);
        Assert.Single(result.DetectedBoundaries);
    }

    private static IReadOnlyList<PageClassification> Build(params PageClass[] classes)
    {
        var list = new List<PageClassification>(classes.Length);
        for (int i = 0; i < classes.Length; i++)
        {
            list.Add(new PageClassification(i + 1, classes[i], "word"));
        }
        return list;
    }
}
