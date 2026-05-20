using BirdUp.Models;

namespace BirdUp.Pipeline;

public sealed class CycleValidator : ICycleValidator
{
    private readonly int _configuredPeriod;

    public CycleValidator(int configuredPeriod)
    {
        _configuredPeriod = configuredPeriod;
    }

    public CycleValidationResult Validate(IReadOnlyList<PageClassification> classifications)
    {
        var known = new List<PageClassification>(classifications.Count);
        foreach (var c in classifications)
        {
            if (c.Class != PageClass.Unknown)
                known.Add(c);
        }

        if (known.Count == 0)
        {
            return new CycleValidationResult(
                _configuredPeriod,
                0,
                false,
                Array.Empty<SetBoundary>());
        }

        var blocks = new List<(PageClass SetType, int StartPage, int EndPage)>();
        foreach (var c in known)
        {
            if (blocks.Count > 0 && blocks[^1].SetType == c.Class)
            {
                var last = blocks[^1];
                blocks[^1] = (last.SetType, last.StartPage, c.PageNumber);
            }
            else
            {
                blocks.Add((c.Class, c.PageNumber, c.PageNumber));
            }
        }

        var uniqueTypes = new List<PageClass>();
        foreach (var (setType, _, _) in blocks)
        {
            if (!uniqueTypes.Contains(setType))
                uniqueTypes.Add(setType);
        }

        int period = uniqueTypes.Count;

        for (int i = 0; i < blocks.Count; i++)
        {
            if (blocks[i].SetType != uniqueTypes[i % period])
            {
                period = 0;
                break;
            }
        }

        var boundaries = new List<SetBoundary>(blocks.Count);
        foreach (var (setType, start, end) in blocks)
        {
            boundaries.Add(new SetBoundary(start, end, setType));
        }

        return new CycleValidationResult(
            _configuredPeriod,
            period,
            _configuredPeriod == period,
            boundaries);
    }
}
