namespace BirdUp.Models;

public sealed record WriterConfig(
    string OutputDirectory,
    int BatchSize = 100_000,
    string Compression = "Snappy",
    string FilePrefix = "part"
);

public sealed record WriterProgress(
    long RowsWritten,
    int FilesWritten,
    string? CurrentFile
);
