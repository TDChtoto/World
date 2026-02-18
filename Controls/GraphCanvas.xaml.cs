using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Shapes;
using WorldArchive.ViewModels;

namespace WorldArchive.Controls;

public partial class GraphCanvas : UserControl
{
    private readonly Dictionary<Guid, Border> _nodes = [];
    private readonly Dictionary<Guid, Point> _positions = [];
    private Point _dragStart;
    private bool _dragging;
    private Border? _dragNode;

    public GraphCanvas()
    {
        InitializeComponent();
        Loaded += (_, _) => Redraw();
        SizeChanged += (_, _) => Redraw();
    }

    public static readonly DependencyProperty ViewModelProperty = DependencyProperty.Register(
        nameof(ViewModel), typeof(MainViewModel), typeof(GraphCanvas), new PropertyMetadata(null, OnVmChanged));

    public MainViewModel? ViewModel
    {
        get => (MainViewModel?)GetValue(ViewModelProperty);
        set => SetValue(ViewModelProperty, value);
    }

    private static void OnVmChanged(DependencyObject d, DependencyPropertyChangedEventArgs e)
    {
        if (d is GraphCanvas canvas)
        {
            canvas.Redraw();
        }
    }

    public void Redraw()
    {
        if (ViewModel is null)
        {
            return;
        }

        GraphSurface.Children.Clear();
        _nodes.Clear();

        var worlds = ViewModel.Worlds.ToList();
        var cards = ViewModel.Cards.ToList();
        var validIds = worlds.Select(w => w.Id).Concat(cards.Select(c => c.Id)).ToHashSet();
        foreach (var stale in _positions.Keys.Where(k => !validIds.Contains(k)).ToList())
        {
            _positions.Remove(stale);
        }

        var cx = Math.Max(400, ActualWidth / 2);
        var cy = Math.Max(260, ActualHeight / 2);
        var radius = Math.Clamp(Math.Min(ActualWidth, ActualHeight) / 3, 140, 280);

        for (var i = 0; i < worlds.Count; i++)
        {
            var angle = 2 * Math.PI * i / Math.Max(1, worlds.Count);
            var fallback = new Point(cx + Math.Cos(angle) * radius, cy + Math.Sin(angle) * radius);
            var position = ResolvePosition(worlds[i].Id, fallback);
            AddNode(worlds[i].Id, worlds[i].Name, worlds[i].ColorHex, position.X, position.Y, true);
        }

        var worldCounters = new Dictionary<Guid, int>();
        for (var i = 0; i < cards.Count; i++)
        {
            if (!_nodes.TryGetValue(cards[i].WorldId, out var worldNode))
            {
                continue;
            }

            if (!worldCounters.ContainsKey(cards[i].WorldId))
            {
                worldCounters[cards[i].WorldId] = 0;
            }

            var localIndex = worldCounters[cards[i].WorldId]++;
            var baseX = Canvas.GetLeft(worldNode) + 40;
            var baseY = Canvas.GetTop(worldNode) + 40;
            var fallback = new Point(baseX + (localIndex % 4) * 85 - 120, baseY + (localIndex / 4) * 65 - 90);
            var position = ResolvePosition(cards[i].Id, fallback);
            AddNode(cards[i].Id, cards[i].Title, cards[i].ColorHex, position.X, position.Y, false);
            DrawEdge(cards[i].Id, cards[i].WorldId, "#4F5A73");
        }

        var drawnLinks = new HashSet<string>();
        foreach (var card in cards)
        {
            foreach (var linked in card.LinkedCardIds)
            {
                if (!_nodes.ContainsKey(linked))
                {
                    continue;
                }

                var edgeKey = card.Id.CompareTo(linked) < 0 ? $"{card.Id}:{linked}" : $"{linked}:{card.Id}";
                if (drawnLinks.Add(edgeKey))
                {
                    DrawEdge(card.Id, linked, "#6AA9FF");
                }
            }
        }
    }

    private Point ResolvePosition(Guid id, Point fallback)
    {
        if (!_positions.TryGetValue(id, out var position))
        {
            _positions[id] = fallback;
            return fallback;
        }

        return position;
    }

    private void AddNode(Guid id, string text, string colorHex, double x, double y, bool isWorld)
    {
        var node = new Border
        {
            Width = isWorld ? 130 : 110,
            Height = isWorld ? 60 : 50,
            CornerRadius = new CornerRadius(10),
            Background = new SolidColorBrush(ParseColor(colorHex, isWorld ? "#3E5F8A" : "#3A3F52")),
            BorderThickness = new Thickness(1),
            BorderBrush = new SolidColorBrush(Color.FromRgb(220, 220, 220)),
            Child = new TextBlock
            {
                Text = text,
                Foreground = GetContrastBrush(ParseColor(colorHex, isWorld ? "#3E5F8A" : "#3A3F52")),
                VerticalAlignment = VerticalAlignment.Center,
                HorizontalAlignment = HorizontalAlignment.Center,
                TextAlignment = TextAlignment.Center,
                TextTrimming = TextTrimming.CharacterEllipsis,
                Margin = new Thickness(8)
            },
            Tag = id
        };

        node.MouseLeftButtonDown += Node_MouseLeftButtonDown;
        node.MouseMove += Node_MouseMove;
        node.MouseLeftButtonUp += Node_MouseLeftButtonUp;

        Canvas.SetLeft(node, x);
        Canvas.SetTop(node, y);
        Panel.SetZIndex(node, 2);
        GraphSurface.Children.Add(node);
        _nodes[id] = node;
    }

    private void DrawEdge(Guid a, Guid b, string colorHex)
    {
        if (!_nodes.TryGetValue(a, out var na) || !_nodes.TryGetValue(b, out var nb))
        {
            return;
        }

        var line = new Line
        {
            X1 = Canvas.GetLeft(na) + na.Width / 2,
            Y1 = Canvas.GetTop(na) + na.Height / 2,
            X2 = Canvas.GetLeft(nb) + nb.Width / 2,
            Y2 = Canvas.GetTop(nb) + nb.Height / 2,
            Stroke = new SolidColorBrush(ParseColor(colorHex, "#6A738B")),
            StrokeThickness = 1.5,
            Opacity = 0.85
        };

        Panel.SetZIndex(line, 1);
        GraphSurface.Children.Add(line);
    }


    private static Brush GetContrastBrush(Color color)
    {
        var luminance = (0.2126 * color.R + 0.7152 * color.G + 0.0722 * color.B) / 255.0;
        return luminance > 0.58 ? Brushes.Black : Brushes.White;
    }

    private static Color ParseColor(string? colorHex, string fallbackHex)
    {
        try
        {
            return (Color)ColorConverter.ConvertFromString(string.IsNullOrWhiteSpace(colorHex) ? fallbackHex : colorHex);
        }
        catch
        {
            return (Color)ColorConverter.ConvertFromString(fallbackHex);
        }
    }

    private void Node_MouseLeftButtonDown(object sender, MouseButtonEventArgs e)
    {
        _dragNode = sender as Border;
        _dragStart = e.GetPosition(GraphSurface);
        _dragging = _dragNode != null;
        _dragNode?.CaptureMouse();
    }

    private void Node_MouseMove(object sender, MouseEventArgs e)
    {
        if (!_dragging || _dragNode is null)
        {
            return;
        }

        var p = e.GetPosition(GraphSurface);
        var dx = p.X - _dragStart.X;
        var dy = p.Y - _dragStart.Y;

        Canvas.SetLeft(_dragNode, Canvas.GetLeft(_dragNode) + dx);
        Canvas.SetTop(_dragNode, Canvas.GetTop(_dragNode) + dy);
        _dragStart = p;
    }

    private void Node_MouseLeftButtonUp(object sender, MouseButtonEventArgs e)
    {
        if (_dragNode?.Tag is Guid id)
        {
            _positions[id] = new Point(Canvas.GetLeft(_dragNode), Canvas.GetTop(_dragNode));
        }

        _dragging = false;
        _dragNode?.ReleaseMouseCapture();
        _dragNode = null;
        Redraw();
    }
}
