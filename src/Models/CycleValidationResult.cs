namespace BirdUp.Models;

public sealed record CycleValidationResult(
    int ConfiguredPeriod,
    int DetectedPeriod,
    bool PeriodMatches,
    IReadOnlyList<SetBoundary> DetectedBoundaries
);
