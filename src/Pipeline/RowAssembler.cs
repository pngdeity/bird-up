using BirdUp.Models;
using Microsoft.Extensions.Logging;

namespace BirdUp.Pipeline;

public sealed class RowAssembler : IRowAssembler
{
    private readonly ILogger<RowAssembler> _logger;
    private const double YTolerance = 1.0;

    public RowAssembler(ILogger<RowAssembler> logger)
    {
        _logger = logger;
    }

    public IReadOnlyList<AssembledRow> AssembleRows(
        IReadOnlyList<ExtractedWord> words,
        PageClass pageClass,
        IReadOnlyList<ColumnSchema> columns)
    {
        if (words.Count == 0 || columns.Count == 0)
            return Array.Empty<AssembledRow>();

        var columnWords = new Dictionary<string, List<ExtractedWord>>();
        foreach (var col in columns)
            columnWords[col.Name] = new List<ExtractedWord>();

        var unassigned = new List<ExtractedWord>();

        foreach (var word in words)
        {
            ColumnSchema? match = null;
            foreach (var col in columns)
            {
                if (word.X >= col.XMin && word.X <= col.XMax)
                {
                    match = col;
                    break;
                }
            }

            if (match != null)
                columnWords[match.Name].Add(word);
            else
                unassigned.Add(word);
        }

        if (unassigned.Count > 0)
        {
            double pct = (double)unassigned.Count / words.Count * 100.0;
            if (pct > 5.0)
            {
                _logger.LogWarning(
                    "{Count} words ({Pct:F1}%) could not be assigned to any column",
                    unassigned.Count,
                    pct);
            }
        }

        var primaryCol = columns[0];
        var primaryWords = columnWords[primaryCol.Name];
        var rowYPositions = DetermineRowYPositions(primaryWords, primaryCol);

        int rowCount = rowYPositions.Count;
        var rowCellMaps = new Dictionary<string, string?>[rowCount];
        for (int i = 0; i < rowCount; i++)
            rowCellMaps[i] = new Dictionary<string, string?>();

        foreach (var col in columns)
        {
            var colWords = columnWords[col.Name];
            colWords.Sort((a, b) => a.Y.CompareTo(b.Y));

            List<string?> cellValues;
            if (col is { Multiline: true, BlockCount: not null })
                cellValues = BuildMultilineCells(colWords, col);
            else
                cellValues = BuildSingleCells(colWords, rowYPositions, col);

            for (int i = 0; i < rowCount; i++)
                rowCellMaps[i][col.Name] = i < cellValues.Count ? cellValues[i] : null;
        }

        int pageNumber = words[0].PageNumber;
        var rows = new List<AssembledRow>(rowCount);
        for (int i = 0; i < rowCount; i++)
        {
            rows.Add(new AssembledRow(pageNumber, i, rowYPositions[i], rowCellMaps[i]));
        }

        return rows;
    }

    private List<double> DetermineRowYPositions(List<ExtractedWord> words, ColumnSchema column)
    {
        if (words.Count == 0)
            return new List<double>();

        words.Sort((a, b) => a.Y.CompareTo(b.Y));

        if (column is { Multiline: true, BlockCount: not null } mCol)
        {
            int blockCount = mCol.BlockCount.Value;
            var ys = new List<double>();
            for (int i = 0; i < words.Count; i += blockCount)
                ys.Add(words[i].Y);
            return ys;
        }

        var clusters = new List<double> { words[0].Y };
        for (int i = 1; i < words.Count; i++)
        {
            if (Math.Abs(words[i].Y - clusters[^1]) >= YTolerance)
                clusters.Add(words[i].Y);
        }

        return clusters;
    }

    private List<string?> BuildMultilineCells(List<ExtractedWord> words, ColumnSchema column)
    {
        int blockCount = column.BlockCount!.Value;

        if (words.Count % blockCount != 0)
        {
            _logger.LogError(
                "Multiline column {Name}: word count {WordCount} not divisible by block count {BlockCount}",
                column.Name,
                words.Count,
                blockCount);
        }

        var cells = new List<string?>();
        for (int i = 0; i < words.Count; i += blockCount)
        {
            var block = words.GetRange(i, Math.Min(blockCount, words.Count - i));
            block.Sort((a, b) => a.Y.CompareTo(b.Y));
            cells.Add(string.Join(column.JoinSeparator ?? " ", block.Select(w => w.Text)));
        }

        return cells;
    }

    private List<string?> BuildSingleCells(
        List<ExtractedWord> words,
        List<double> rowYs,
        ColumnSchema column)
    {
        var cells = new string?[rowYs.Count];
        int wordIdx = 0;

        for (int rowIdx = 0; rowIdx < rowYs.Count && wordIdx < words.Count; rowIdx++)
        {
            if (Math.Abs(words[wordIdx].Y - rowYs[rowIdx]) < YTolerance)
            {
                cells[rowIdx] = words[wordIdx].Text;
                wordIdx++;
            }
        }

        if (wordIdx < words.Count)
        {
            _logger.LogWarning(
                "Column {Name}: {Extra} word(s) do not match any row Y position",
                column.Name,
                words.Count - wordIdx);
        }

        return cells.ToList();
    }
}
