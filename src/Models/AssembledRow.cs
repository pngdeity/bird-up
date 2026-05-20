namespace BirdUp.Models;

public sealed record AssembledRow(
    int PageNumber,
    int RowIndex,
    double YPosition,
    IReadOnlyDictionary<string, string?> Cells
);
