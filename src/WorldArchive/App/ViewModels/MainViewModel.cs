using System.Collections.ObjectModel;
using System.Linq;
using System.Windows;
using System.Windows.Input;
using Microsoft.Win32;
using WorldArchive.App.Controls;
using WorldArchive.App.Models;
using WorldArchive.App.Services;

namespace WorldArchive.App.ViewModels;

public class MainViewModel : ViewModelBase
{
    private readonly DataService _dataService = new();
    private AppData _data;
    private string _activeTab = "Хранилище";
    private WorldEntity? _selectedWorld;
    private CardEntity? _selectedCard;
    private string _searchText = string.Empty;
    private string _newWorldName = string.Empty;
    private string _newWorldColor = "#2563EB";
    private string _newCardTitle = string.Empty;
    private string _newCardText = string.Empty;
    private string _newCardTags = string.Empty;
    private string _newCardColor = "#334155";
    private string _selectedResolution = "1920x1080";

    public MainViewModel()
    {
        _data = _dataService.Load();
        _selectedResolution = _data.Settings.PreferredResolution;
        Worlds = new ObservableCollection<WorldEntity>(_data.Worlds);
        Cards = new ObservableCollection<CardEntity>(_data.Cards);
        Links = new ObservableCollection<LinkEntity>(_data.Links);
        FilteredCards = new ObservableCollection<CardEntity>();
        ApplySearch();

        OpenTabCommand = new RelayCommand(p => ActiveTab = p?.ToString() ?? "Хранилище");
        AddWorldCommand = new RelayCommand(_ => AddWorld(), _ => !string.IsNullOrWhiteSpace(NewWorldName));
        SelectWorldCommand = new RelayCommand(p => SelectedWorld = p as WorldEntity);
        AddWorldImageCommand = new RelayCommand(_ => AddWorldImage(), _ => SelectedWorld is not null);
        AddCardCommand = new RelayCommand(_ => AddCard(), _ => SelectedWorld is not null && !string.IsNullOrWhiteSpace(NewCardTitle));
        AddLinkCommand = new RelayCommand(_ => AddLink(), _ => SelectedCard is not null && SecondaryLinkCard is not null && SecondaryLinkCard.Id != SelectedCard.Id);
        SaveResolutionCommand = new RelayCommand(_ => SaveResolution());
        EnterKeyCommand = new RelayCommand(_ => HandleEnter());
    }

    public ObservableCollection<WorldEntity> Worlds { get; }
    public ObservableCollection<CardEntity> Cards { get; }
    public ObservableCollection<LinkEntity> Links { get; }
    public ObservableCollection<CardEntity> FilteredCards { get; }
    public List<string> Resolutions { get; } = ["1280x720", "1600x900", "1920x1080", "2560x1440"];

    public ICommand OpenTabCommand { get; }
    public ICommand AddWorldCommand { get; }
    public ICommand SelectWorldCommand { get; }
    public ICommand AddWorldImageCommand { get; }
    public ICommand AddCardCommand { get; }
    public ICommand AddLinkCommand { get; }
    public ICommand SaveResolutionCommand { get; }
    public ICommand EnterKeyCommand { get; }

    public string ActiveTab { get => _activeTab; set { _activeTab = value; Raise(); } }

    public WorldEntity? SelectedWorld
    {
        get => _selectedWorld;
        set
        {
            _selectedWorld = value;
            Raise();
            Raise(nameof(WorldCards));
        }
    }

    public CardEntity? SelectedCard
    {
        get => _selectedCard;
        set { _selectedCard = value; Raise(); }
    }

    public CardEntity? SecondaryLinkCard { get; set; }

    public IEnumerable<CardEntity> WorldCards => SelectedWorld is null ? [] : Cards.Where(c => c.WorldId == SelectedWorld.Id);

    public string SearchText
    {
        get => _searchText;
        set
        {
            _searchText = value;
            Raise();
            ApplySearch();
        }
    }

    public string NewWorldName { get => _newWorldName; set { _newWorldName = value; Raise(); } }
    public string NewWorldColor { get => _newWorldColor; set { _newWorldColor = value; Raise(); } }
    public string NewCardTitle { get => _newCardTitle; set { _newCardTitle = value; Raise(); } }
    public string NewCardText { get => _newCardText; set { _newCardText = value; Raise(); } }
    public string NewCardTags { get => _newCardTags; set { _newCardTags = value; Raise(); } }
    public string NewCardColor { get => _newCardColor; set { _newCardColor = value; Raise(); } }
    public string SelectedResolution { get => _selectedResolution; set { _selectedResolution = value; Raise(); } }

    public string AuthorInfo => "Создано для команды EpicSausage · Автор: TDChtoto";

    public IEnumerable<CardEntity> LinkCandidates => Cards;

    public IEnumerable<LinkEntity> SelectedCardLinks =>
        SelectedCard is null ? [] : Links.Where(l => l.FromCardId == SelectedCard.Id || l.ToCardId == SelectedCard.Id);

    private void AddWorld()
    {
        var world = new WorldEntity
        {
            Name = NewWorldName.Trim(),
            ColorHex = NewWorldColor,
            Description = "Новый мир"
        };
        Worlds.Add(world);
        _data.Worlds.Add(world);
        NewWorldName = string.Empty;
        Save();
    }

    private void AddWorldImage()
    {
        if (SelectedWorld is null) return;
        var dialog = new OpenFileDialog
        {
            Filter = "Images|*.png;*.jpg;*.jpeg;*.webp;*.bmp"
        };

        if (dialog.ShowDialog() == true)
        {
            SelectedWorld.ImagePath = _dataService.ImportImage(dialog.FileName);
            Raise(nameof(Worlds));
            Save();
        }
    }

    private void AddCard()
    {
        if (SelectedWorld is null) return;
        var card = new CardEntity
        {
            WorldId = SelectedWorld.Id,
            Title = NewCardTitle.Trim(),
            Text = NewCardText.Trim(),
            Tags = NewCardTags.Trim(),
            ColorHex = NewCardColor
        };
        Cards.Add(card);
        _data.Cards.Add(card);
        NewCardTitle = string.Empty;
        NewCardText = string.Empty;
        NewCardTags = string.Empty;
        Raise(nameof(WorldCards));
        ApplySearch();
        Save();
    }

    private void AddLink()
    {
        if (SelectedCard is null || SecondaryLinkCard is null) return;
        var link = new LinkEntity
        {
            FromCardId = SelectedCard.Id,
            ToCardId = SecondaryLinkCard.Id,
            Label = "связано"
        };
        Links.Add(link);
        _data.Links.Add(link);
        Raise(nameof(SelectedCardLinks));
        Save();
    }

    private void ApplySearch()
    {
        FilteredCards.Clear();
        var needle = SearchText.Trim().ToLowerInvariant();
        var result = string.IsNullOrWhiteSpace(needle)
            ? Cards
            : new ObservableCollection<CardEntity>(Cards.Where(c =>
                c.Title.ToLowerInvariant().Contains(needle)
                || c.Text.ToLowerInvariant().Contains(needle)
                || c.Tags.ToLowerInvariant().Contains(needle)));

        foreach (var item in result)
        {
            FilteredCards.Add(item);
        }
    }

    private void SaveResolution()
    {
        _data.Settings.PreferredResolution = SelectedResolution;
        Save();

        var parts = SelectedResolution.Split('x');
        if (parts.Length == 2 && double.TryParse(parts[0], out var w) && double.TryParse(parts[1], out var h))
        {
            Application.Current.MainWindow.Width = w;
            Application.Current.MainWindow.Height = h;
        }
    }

    private void HandleEnter()
    {
        if (ActiveTab == "Хранилище" && !string.IsNullOrWhiteSpace(NewWorldName))
        {
            AddWorld();
            return;
        }

        if (ActiveTab == "Карточки" && SelectedWorld is not null && !string.IsNullOrWhiteSpace(NewCardTitle))
        {
            AddCard();
        }
    }

    public void Save() => _dataService.Save(_data);
}
