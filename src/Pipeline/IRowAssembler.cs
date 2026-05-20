using BirdUp.Models;

namespace BirdUp.Pipeline;

public interface IRowAssembler
{
    IReadOnlyList<AssembledRow> AssembleRows(
        IReadOnlyList<ExtractedWord> words,
        PageClass pageClass,
        IReadOnlyList<ColumnSchema> columns);
}
