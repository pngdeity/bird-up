using BirdUp.Models;

namespace BirdUp.Pipeline;

public interface IPreflightValidator
{
    Task<PreflightReport> ValidateAsync(
        string pdfPath,
        string schemaPath,
        int sampleCount = 20,
        CancellationToken cancellationToken = default);
}
