namespace WorldArchive.Models;

public class AppDataModel
{
    public List<WorldModel> Worlds { get; set; } = [];
    public List<CardModel> Cards { get; set; } = [];
    public AppSettings Settings { get; set; } = new();
}
