using BirdUp.Models;

namespace BirdUp.Pipeline;

public interface IPageStitcher
{
    IAsyncEnumerable<StitchedRow> Stitch(
        IAsyncEnumerable<AssembledRow> rows,
        int cycleSize = 3,
        CancellationToken cancellationToken = default);
}
