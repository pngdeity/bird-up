namespace BirdUp.Models;

public sealed record ExtractedWord(
    int PageNumber,
    double X,
    double Y,
    double Width,
    double Height,
    string Text
);
