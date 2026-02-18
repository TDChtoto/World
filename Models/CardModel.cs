namespace WorldArchive.Models;

public class CardModel
{
    public Guid Id { get; set; } = Guid.NewGuid();
    public Guid WorldId { get; set; }
    public string Title { get; set; } = "Новая карточка";
    public string Content { get; set; } = string.Empty;
    public string ColorHex { get; set; } = "#3A3F52";
    public List<string> Tags { get; set; } = [];
    public List<Guid> LinkedCardIds { get; set; } = [];

    public string TagsText => string.Join(", ", Tags);
}
