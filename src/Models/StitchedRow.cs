namespace BirdUp.Models;

public sealed record StitchedRow(
    long RowIndex,
    IReadOnlyDictionary<string, string?> Cells,
    int SetAPage,
    int SetBPage,
    int SetCPage,
    int SetARowIndex,
    int SetBRowIndex,
    int SetCRowIndex
);
