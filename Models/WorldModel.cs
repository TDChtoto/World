namespace WorldArchive.Models;

public class WorldModel
{
    public Guid Id { get; set; } = Guid.NewGuid();
    public string Name { get; set; } = "Новый мир";
    public string Description { get; set; } = string.Empty;
    public string? CoverImagePath { get; set; }
    public string ColorHex { get; set; } = "#3E5F8A";
}
