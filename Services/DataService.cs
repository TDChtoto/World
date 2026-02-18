using System.IO;
using System.Text.Json;
using WorldArchive.Models;

namespace WorldArchive.Services;

public class DataService
{
    private readonly string _baseFolder;
    private readonly string _imagesFolder;
    private readonly string _dbPath;

    public DataService()
    {
        _baseFolder = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "WorldArchive");
        _imagesFolder = Path.Combine(_baseFolder, "images");
        _dbPath = Path.Combine(_baseFolder, "database.json");

        Directory.CreateDirectory(_baseFolder);
        Directory.CreateDirectory(_imagesFolder);
    }

    public AppDataModel Load()
    {
        if (!File.Exists(_dbPath))
        {
            return new AppDataModel();
        }

        try
        {
            var json = File.ReadAllText(_dbPath);
            return JsonSerializer.Deserialize<AppDataModel>(json) ?? new AppDataModel();
        }
        catch
        {
            var backupPath = Path.Combine(_baseFolder, $"database.corrupted.{DateTime.Now:yyyyMMddHHmmss}.json");
            File.Copy(_dbPath, backupPath, overwrite: true);
            return new AppDataModel();
        }
    }

    public void Save(AppDataModel data)
    {
        var tempPath = _dbPath + ".tmp";
        var json = JsonSerializer.Serialize(data, new JsonSerializerOptions { WriteIndented = true });
        File.WriteAllText(tempPath, json);
        File.Move(tempPath, _dbPath, overwrite: true);
    }

    public string CopyImageToStorage(string sourcePath)
    {
        if (!File.Exists(sourcePath))
        {
            return string.Empty;
        }

        var ext = Path.GetExtension(sourcePath);
        var fileName = $"{Guid.NewGuid()}{ext}";
        var target = Path.Combine(_imagesFolder, fileName);
        File.Copy(sourcePath, target, overwrite: true);
        return target;
    }
}
