using System.Collections.ObjectModel;
using System.IO;
using System.Linq;
using System.Runtime.CompilerServices;
using System.Windows.Input;
using Microsoft.Win32;
using WorldArchive.Models;
using WorldArchive.Services;

namespace WorldArchive.ViewModels;

public enum AppPage
{
    Storage,
    Cards,
    Search,
    Graph,
    Settings
}

public class MainViewModel : ObservableObject
{
    private readonly DataService _dataService = new();
    private readonly AppDataModel _data;

    private AppPage _currentPage = AppPage.Storage;
    private WorldModel? _selectedWorld;
    private CardModel? _selectedCard;
    private string _searchQuery = string.Empty;
    private string _newWorldName = string.Empty;
    private string _newWorldDescription = string.Empty;
    private string _newWorldColor = "#3E5F8A";
    private string? _newWorldImagePath;
    private string _newCardTitle = string.Empty;
    private string _newCardText = string.Empty;
    private string _newCardTags = string.Empty;
    private string _newCardColor = "#3A3F52";

    public ObservableCollection<WorldModel> Worlds { get; }
    public ObservableCollection<CardModel> Cards { get; }
    public ObservableCollection<CardModel> FilteredCards { get; } = [];
    public ObservableCollection<CardModel> WorldCards { get; } = [];

    public ICommand NavigateCommand { get; }
    public ICommand AddWorldCommand { get; }
    public ICommand PickWorldImageCommand { get; }
    public ICommand OpenWorldCommand { get; }
    public ICommand AddCardCommand { get; }
    public ICommand SearchCommand { get; }
    public ICommand LinkSelectedCardsCommand { get; }
    public ICommand SaveCommand { get; }

    public MainViewModel()
    {
        _data = _dataService.Load();
        Worlds = new ObservableCollection<WorldModel>(_data.Worlds);
        Cards = new ObservableCollection<CardModel>(_data.Cards.Where(c => _data.Worlds.Any(w => w.Id == c.WorldId)));

        NavigateCommand = new RelayCommand(p => CurrentPage = Enum.TryParse<AppPage>(p?.ToString(), out var page) ? page : AppPage.Storage);
        AddWorldCommand = new RelayCommand(_ => AddWorld());
        PickWorldImageCommand = new RelayCommand(_ => PickWorldImage());
        OpenWorldCommand = new RelayCommand(p => OpenWorld(p as WorldModel));
        AddCardCommand = new RelayCommand(_ => AddCard());
        SearchCommand = new RelayCommand(_ => RebuildSearch());
        LinkSelectedCardsCommand = new RelayCommand(_ => LinkSelectedCards(), _ => SelectedCard != null);
        SaveCommand = new RelayCommand(_ => Persist());

        SelectedWorld = Worlds.FirstOrDefault();
        RebuildSearch();
        RebuildWorldCards();
    }

    public AppSettings Settings => _data.Settings;

    public List<string> ResolutionOptions { get; } = ["1920x1080", "1600x900", "1366x768"];

    public AppPage CurrentPage
    {
        get => _currentPage;
        set => SetField(ref _currentPage, value);
    }

    public WorldModel? SelectedWorld
    {
        get => _selectedWorld;
        set
        {
            if (!SetField(ref _selectedWorld, value))
            {
                return;
            }

            RebuildWorldCards();
        }
    }

    public CardModel? SelectedCard
    {
        get => _selectedCard;
        set => SetField(ref _selectedCard, value);
    }

    public string SearchQuery
    {
        get => _searchQuery;
        set
        {
            if (!SetField(ref _searchQuery, value))
            {
                return;
            }

            RebuildSearch();
        }
    }

    public string NewWorldName
    {
        get => _newWorldName;
        set => SetField(ref _newWorldName, value);
    }

    public string NewWorldDescription
    {
        get => _newWorldDescription;
        set => SetField(ref _newWorldDescription, value);
    }

    public string NewWorldColor
    {
        get => _newWorldColor;
        set => SetField(ref _newWorldColor, value);
    }

    public string? NewWorldImagePath
    {
        get => _newWorldImagePath;
        set => SetField(ref _newWorldImagePath, value);
    }

    public string NewCardTitle
    {
        get => _newCardTitle;
        set => SetField(ref _newCardTitle, value);
    }

    public string NewCardText
    {
        get => _newCardText;
        set => SetField(ref _newCardText, value);
    }

    public string NewCardTags
    {
        get => _newCardTags;
        set => SetField(ref _newCardTags, value);
    }

    public string NewCardColor
    {
        get => _newCardColor;
        set => SetField(ref _newCardColor, value);
    }

    public string FooterInfo => "Создано для команды EpicSausage • Автор: TDChtoto";

    private bool SetField<T>(ref T field, T value, [CallerMemberName] string? propertyName = null)
    {
        if (EqualityComparer<T>.Default.Equals(field, value))
        {
            return false;
        }

        field = value;
        OnPropertyChanged(propertyName);
        CommandManager.InvalidateRequerySuggested();
        return true;
    }

    private void AddWorld()
    {
        if (string.IsNullOrWhiteSpace(NewWorldName))
        {
            return;
        }

        string? storedImage = null;
        if (!string.IsNullOrWhiteSpace(NewWorldImagePath) && File.Exists(NewWorldImagePath))
        {
            storedImage = _dataService.CopyImageToStorage(NewWorldImagePath);
        }

        var world = new WorldModel
        {
            Name = NewWorldName.Trim(),
            Description = NewWorldDescription.Trim(),
            ColorHex = NormalizeColor(NewWorldColor, "#3E5F8A"),
            CoverImagePath = string.IsNullOrWhiteSpace(storedImage) ? null : storedImage
        };

        Worlds.Add(world);
        _data.Worlds = Worlds.ToList();
        NewWorldName = string.Empty;
        NewWorldDescription = string.Empty;
        NewWorldImagePath = null;
        SelectedWorld = world;
        Persist();
    }

    private void PickWorldImage()
    {
        var dialog = new OpenFileDialog
        {
            Filter = "Image files|*.png;*.jpg;*.jpeg;*.webp;*.bmp"
        };

        if (dialog.ShowDialog() == true)
        {
            NewWorldImagePath = dialog.FileName;
        }
    }

    private void OpenWorld(WorldModel? world)
    {
        if (world is null)
        {
            return;
        }

        SelectedWorld = world;
        CurrentPage = AppPage.Cards;
    }

    private void AddCard()
    {
        if (SelectedWorld is null || string.IsNullOrWhiteSpace(NewCardTitle))
        {
            return;
        }

        var tags = NewCardTags
            .Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries)
            .Distinct(StringComparer.OrdinalIgnoreCase)
            .ToList();

        var card = new CardModel
        {
            WorldId = SelectedWorld.Id,
            Title = NewCardTitle.Trim(),
            Content = NewCardText.Trim(),
            ColorHex = NormalizeColor(NewCardColor, "#3A3F52"),
            Tags = tags
        };

        Cards.Add(card);
        _data.Cards = Cards.ToList();
        SelectedCard = card;
        NewCardTitle = string.Empty;
        NewCardText = string.Empty;
        NewCardTags = string.Empty;
        RebuildSearch();
        RebuildWorldCards();
        Persist();
    }

    private void LinkSelectedCards()
    {
        if (SelectedCard is null)
        {
            return;
        }

        var sameWorldCard = WorldCards.FirstOrDefault(c => c.Id != SelectedCard.Id);
        if (sameWorldCard is null)
        {
            return;
        }

        if (!SelectedCard.LinkedCardIds.Contains(sameWorldCard.Id))
        {
            SelectedCard.LinkedCardIds.Add(sameWorldCard.Id);
        }

        if (!sameWorldCard.LinkedCardIds.Contains(SelectedCard.Id))
        {
            sameWorldCard.LinkedCardIds.Add(SelectedCard.Id);
        }

        Persist();
        RebuildWorldCards();
    }

    private void RebuildSearch()
    {
        FilteredCards.Clear();
        var query = SearchQuery.Trim();

        IEnumerable<CardModel> result = Cards;
        if (!string.IsNullOrWhiteSpace(query))
        {
            result = Cards.Where(c =>
                c.Title.Contains(query, StringComparison.OrdinalIgnoreCase)
                || c.Content.Contains(query, StringComparison.OrdinalIgnoreCase)
                || c.Tags.Any(t => t.Contains(query, StringComparison.OrdinalIgnoreCase)));
        }

        foreach (var card in result)
        {
            FilteredCards.Add(card);
        }
    }

    private void RebuildWorldCards()
    {
        WorldCards.Clear();
        if (SelectedWorld is null)
        {
            return;
        }

        foreach (var card in Cards.Where(c => c.WorldId == SelectedWorld.Id))
        {
            WorldCards.Add(card);
        }
    }

    private static string NormalizeColor(string value, string fallback)
    {
        var candidate = value?.Trim();
        if (string.IsNullOrWhiteSpace(candidate))
        {
            return fallback;
        }

        return candidate.StartsWith('#') ? candidate : fallback;
    }

    public void Persist()
    {
        _data.Worlds = Worlds.ToList();
        _data.Cards = Cards.ToList();
        _dataService.Save(_data);
    }
}
