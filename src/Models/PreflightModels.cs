namespace BirdUp.Models;

public enum PreflightVerdict { Go, NoGo, NeedsReview }

public sealed record SampleSite(
    int PageNumber,
    PageClass DetectedClass,
    PageClass ExpectedClass,
    bool ClassMatch,
    IReadOnlyDictionary<string, double> ActualXPositions,
    IReadOnlyDictionary<string, double> ConfiguredXPositions,
    IReadOnlyDictionary<string, double> Offsets,
    string? FirstWord
);

public sealed record PreflightReport(
    string PdfPath,
    int TotalPages,
    int PagesSampled,
    IReadOnlyList<SampleSite> Samples,
    PreflightVerdict Verdict,
    string Reason,
    double? GlobalOffset,
    string? ProposedSchemaPath,
    IReadOnlyList<SetBoundary> DetectedBoundaries,
    bool BoundariesMatchConfig,
    IReadOnlyList<string> Warnings
);
