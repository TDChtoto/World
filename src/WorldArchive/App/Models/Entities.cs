namespace WorldArchive.App.Models;

public class WorldEntity
{
    public Guid Id { get; set; } = Guid.NewGuid();
    public string Name { get; set; } = string.Empty;
    public string Description { get; set; } = string.Empty;
    public string? ImagePath { get; set; }
    public string ColorHex { get; set; } = "#2563EB";
}

public class CardEntity
{
    public Guid Id { get; set; } = Guid.NewGuid();
    public Guid WorldId { get; set; }
    public string Title { get; set; } = string.Empty;
    public string Text { get; set; } = string.Empty;
    public string Tags { get; set; } = string.Empty;
    public string ColorHex { get; set; } = "#334155";
}

public class LinkEntity
{
    public Guid Id { get; set; } = Guid.NewGuid();
    public Guid FromCardId { get; set; }
    public Guid ToCardId { get; set; }
    public string Label { get; set; } = "связь";
}

public class SettingsEntity
{
    public string PreferredResolution { get; set; } = "1920x1080";
}

public class AppData
{
    public List<WorldEntity> Worlds { get; set; } = [];
    public List<CardEntity> Cards { get; set; } = [];
    public List<LinkEntity> Links { get; set; } = [];
    public SettingsEntity Settings { get; set; } = new();
}
