using BirdUp.Models;
using BirdUp.Pipeline;
using Microsoft.Extensions.Logging;

namespace BirdUp.Tests;

public class RowAssemblerTests
{
    private static ILogger<RowAssembler> CreateLogger() =>
        Microsoft.Extensions.Logging.Abstractions.NullLoggerFactory.Instance.CreateLogger<RowAssembler>();
    private static readonly ColumnSchema[] SetAColumns =
    [
        new("incident_id", 47.8, 57.8, "uuid"),
        new("agency_name", 254.0, 435.0, "text"),
        new("agency_code", 435.0, 465.0, "text"),
    ];

    [Fact]
    public void AssembleRows_ThreeWordsSameY_DifferentX_ReturnsOneRowWithThreeColumns()
    {
        var words = new ExtractedWord[]
        {
            new(1, 50.0, 100.0, 5.0, 10.0, "uuid-1"),
            new(1, 260.0, 100.0, 20.0, 10.0, "AgencyOne"),
            new(1, 440.0, 100.0, 15.0, 10.0, "A1"),
        };
        var assembler = new RowAssembler(CreateLogger());

        var rows = assembler.AssembleRows(words, PageClass.A, SetAColumns);

        Assert.Single(rows);
        Assert.Equal(0, rows[0].RowIndex);
        Assert.Equal(100.0, rows[0].YPosition);
        Assert.Equal("uuid-1", rows[0].Cells["incident_id"]);
        Assert.Equal("AgencyOne", rows[0].Cells["agency_name"]);
        Assert.Equal("A1", rows[0].Cells["agency_code"]);
    }

    [Fact]
    public void AssembleRows_ThreeWordsDifferentY_SameX_ReturnsThreeRowsWithOneColumn()
    {
        var columns = new ColumnSchema[] { new("test_col", 40.0, 60.0, "text") };
        var words = new ExtractedWord[]
        {
            new(1, 50.0, 100.0, 5.0, 10.0, "row0"),
            new(1, 50.0, 200.0, 5.0, 10.0, "row1"),
            new(1, 50.0, 300.0, 5.0, 10.0, "row2"),
        };
        var assembler = new RowAssembler(CreateLogger());

        var rows = assembler.AssembleRows(words, PageClass.A, columns);

        Assert.Equal(3, rows.Count);
        Assert.Equal(100.0, rows[0].YPosition);
        Assert.Equal("row0", rows[0].Cells["test_col"]);
        Assert.Equal(200.0, rows[1].YPosition);
        Assert.Equal("row1", rows[1].Cells["test_col"]);
        Assert.Equal(300.0, rows[2].YPosition);
        Assert.Equal("row2", rows[2].Cells["test_col"]);
        Assert.Equal(0, rows[0].RowIndex);
        Assert.Equal(1, rows[1].RowIndex);
        Assert.Equal(2, rows[2].RowIndex);
    }

    [Fact]
    public void AssembleRows_MultilineBlockCount2_SixWordsAlternatingY_ReturnsThreeCells()
    {
        var columns = new ColumnSchema[]
        {
            new("multi_col", 40.0, 60.0, "text", Multiline: true, BlockCount: 2, JoinSeparator: " "),
        };
        var words = new ExtractedWord[]
        {
            new(1, 50.0, 10.0, 5.0, 8.0, "a1"),
            new(1, 50.0, 11.0, 5.0, 8.0, "a2"),
            new(1, 50.0, 20.0, 5.0, 8.0, "b1"),
            new(1, 50.0, 21.0, 5.0, 8.0, "b2"),
            new(1, 50.0, 30.0, 5.0, 8.0, "c1"),
            new(1, 50.0, 31.0, 5.0, 8.0, "c2"),
        };
        var assembler = new RowAssembler(CreateLogger());

        var rows = assembler.AssembleRows(words, PageClass.B, columns);

        Assert.Equal(3, rows.Count);
        Assert.Equal(10.0, rows[0].YPosition);
        Assert.Equal("a1 a2", rows[0].Cells["multi_col"]);
        Assert.Equal(20.0, rows[1].YPosition);
        Assert.Equal("b1 b2", rows[1].Cells["multi_col"]);
        Assert.Equal(30.0, rows[2].YPosition);
        Assert.Equal("c1 c2", rows[2].Cells["multi_col"]);
    }

    [Fact]
    public void AssembleRows_WordOutsideAllXRanges_ReturnsEmpty()
    {
        var words = new ExtractedWord[]
        {
            new(1, 999.0, 100.0, 5.0, 10.0, "orphan"),
        };
        var assembler = new RowAssembler(CreateLogger());

        var rows = assembler.AssembleRows(words, PageClass.A, SetAColumns);

        Assert.Empty(rows);
    }

    [Fact]
    public void AssembleRows_EmptyWords_ReturnsEmptyList()
    {
        var assembler = new RowAssembler(CreateLogger());

        var rows = assembler.AssembleRows(
            Array.Empty<ExtractedWord>(), PageClass.A, SetAColumns);

        Assert.Empty(rows);
    }

    [Fact]
    public void AssembleRows_EmptyColumns_ReturnsEmptyList()
    {
        var words = new ExtractedWord[]
        {
            new(1, 50.0, 100.0, 5.0, 10.0, "text"),
        };
        var assembler = new RowAssembler(CreateLogger());

        var rows = assembler.AssembleRows(
            words, PageClass.A, Array.Empty<ColumnSchema>());

        Assert.Empty(rows);
    }

    [Fact]
    public void AssembleRows_MissingCellForColumn_ReturnsNullForThatCell()
    {
        var columns = new ColumnSchema[]
        {
            new("col_a", 40.0, 60.0, "text"),
            new("col_b", 200.0, 300.0, "text"),
        };
        var words = new ExtractedWord[]
        {
            new(1, 50.0, 100.0, 5.0, 10.0, "a0"),
            new(1, 50.0, 200.0, 5.0, 10.0, "a1"),
            new(1, 250.0, 100.0, 5.0, 10.0, "b0"),
        };
        var assembler = new RowAssembler(CreateLogger());

        var rows = assembler.AssembleRows(words, PageClass.A, columns);

        Assert.Equal(2, rows.Count);
        Assert.Equal("a0", rows[0].Cells["col_a"]);
        Assert.Equal("b0", rows[0].Cells["col_b"]);
        Assert.Equal("a1", rows[1].Cells["col_a"]);
        Assert.Null(rows[1].Cells["col_b"]);
    }

    [Fact]
    public void AssembleRows_YClusterWithinTolerance_GroupsIntoSingleRow()
    {
        var columns = new ColumnSchema[] { new("col", 40.0, 60.0, "text") };
        var words = new ExtractedWord[]
        {
            new(1, 50.0, 100.0, 5.0, 10.0, "word1"),
            new(1, 50.0, 100.4, 5.0, 10.0, "word2"),
            new(1, 50.0, 101.5, 5.0, 10.0, "word3"),
        };
        var assembler = new RowAssembler(CreateLogger());

        var rows = assembler.AssembleRows(words, PageClass.A, columns);

        Assert.Equal(2, rows.Count);
        Assert.Equal(100.0, rows[0].YPosition);
        Assert.Equal("word1", rows[0].Cells["col"]);
        Assert.Equal(101.5, rows[1].YPosition);
        Assert.Equal("word3", rows[1].Cells["col"]);
    }

    [Fact]
    public void AssembleRows_AllWordsOnSamePage_UsesThatPageNumber()
    {
        var columns = new ColumnSchema[] { new("col", 40.0, 60.0, "text") };
        var words = new ExtractedWord[]
        {
            new(42, 50.0, 100.0, 5.0, 10.0, "text"),
        };
        var assembler = new RowAssembler(CreateLogger());

        var rows = assembler.AssembleRows(words, PageClass.A, columns);

        Assert.Single(rows);
        Assert.Equal(42, rows[0].PageNumber);
    }

    [Fact]
    public void AssembleRows_MultilineWithCustomJoinSeparator_JoinsCorrectly()
    {
        var columns = new ColumnSchema[]
        {
            new("multi", 40.0, 60.0, "text", Multiline: true, BlockCount: 3, JoinSeparator: "|"),
        };
        var words = new ExtractedWord[]
        {
            new(1, 50.0, 10.0, 5.0, 8.0, "x"),
            new(1, 50.0, 10.2, 5.0, 8.0, "y"),
            new(1, 50.0, 10.4, 5.0, 8.0, "z"),
        };
        var assembler = new RowAssembler(CreateLogger());

        var rows = assembler.AssembleRows(words, PageClass.B, columns);

        Assert.Single(rows);
        Assert.Equal("x|y|z", rows[0].Cells["multi"]);
    }

    [Fact]
    public void AssembleRows_MultilineBlockCountMismatch_StillAssemblesWithFloorDivision()
    {
        var columns = new ColumnSchema[]
        {
            new("multi", 40.0, 60.0, "text", Multiline: true, BlockCount: 3, JoinSeparator: " "),
        };
        var words = new ExtractedWord[]
        {
            new(1, 50.0, 10.0, 5.0, 8.0, "a"),
            new(1, 50.0, 10.2, 5.0, 8.0, "b"),
            new(1, 50.0, 10.4, 5.0, 8.0, "c"),
            new(1, 50.0, 20.0, 5.0, 8.0, "d"),
            new(1, 50.0, 20.2, 5.0, 8.0, "e"),
        };
        var assembler = new RowAssembler(CreateLogger());

        var rows = assembler.AssembleRows(words, PageClass.B, columns);

        Assert.Single(rows);
        Assert.Equal("a b c", rows[0].Cells["multi"]);
    }
}
