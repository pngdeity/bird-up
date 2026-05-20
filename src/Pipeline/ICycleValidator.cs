using BirdUp.Models;

namespace BirdUp.Pipeline;

public interface ICycleValidator
{
    CycleValidationResult Validate(IReadOnlyList<PageClassification> classifications);
}
