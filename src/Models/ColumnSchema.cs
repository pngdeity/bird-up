namespace BirdUp.Models;

public sealed record ColumnSchema(
    string Name,
    double XMin,
    double XMax,
    string DataType,
    bool Multiline = false,
    int? BlockCount = null,
    string? JoinSeparator = null
);
