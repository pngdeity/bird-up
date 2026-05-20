using BirdUp.Models;
using UglyToad.PdfPig.Content;

namespace BirdUp.Pipeline;

public interface IPageClassifier
{
    PageClassification Classify(Page page, int pageNumber);
}
