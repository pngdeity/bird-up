using BirdUp.Models;

namespace BirdUp.Pipeline;

public interface IParquetWriter
{
    IAsyncEnumerable<WriterProgress> WriteAsync(
        IAsyncEnumerable<StitchedRow> rows,
        WriterConfig config,
        CancellationToken cancellationToken = default);
}
