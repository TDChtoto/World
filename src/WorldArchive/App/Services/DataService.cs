using System.IO;
using System.Text.Json;
using WorldArchive.App.Models;

namespace WorldArchive.App.Services;

public class DataService
{
    private readonly string _root;
    private readonly string _dataPath;
    private readonly string _imagesDir;
    private readonly JsonSerializerOptions _jsonOptions = new() { WriteIndented = true };

    public DataService()
    {
        _root = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "WorldArchive");
        _dataPath = Path.Combine(_root, "data.json");
        _imagesDir = Path.Combine(_root, "images");
        Directory.CreateDirectory(_root);
        Directory.CreateDirectory(_imagesDir);
    }

    public AppData Load()
    {
        if (!File.Exists(_dataPath))
        {
            return new AppData();
        }

        var json = File.ReadAllText(_dataPath);
        return JsonSerializer.Deserialize<AppData>(json) ?? new AppData();
    }

    public void Save(AppData data)
    {
        File.WriteAllText(_dataPath, JsonSerializer.Serialize(data, _jsonOptions));
    }

    public string ImportImage(string sourcePath)
    {
        var extension = Path.GetExtension(sourcePath);
        var targetName = $"{Guid.NewGuid()}{extension}";
        var targetPath = Path.Combine(_imagesDir, targetName);
        File.Copy(sourcePath, targetPath, true);
        return targetPath;
    }
}
