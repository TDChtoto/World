using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Shapes;
using WorldArchive.App.Models;

namespace WorldArchive.App.Controls;

public partial class GraphCanvas : UserControl
{
    private readonly Dictionary<Guid, Border> _nodes = new();
    private readonly Dictionary<Guid, Point> _positions = new();
    private bool _isDragging;
    private Point _dragStart;
    private Border? _dragNode;

    public IEnumerable<CardEntity>? Cards
    {
        get => (IEnumerable<CardEntity>?)GetValue(CardsProperty);
        set => SetValue(CardsProperty, value);
    }

    public static readonly DependencyProperty CardsProperty = DependencyProperty.Register(
        nameof(Cards), typeof(IEnumerable<CardEntity>), typeof(GraphCanvas), new PropertyMetadata(null, OnInputChanged));

    public IEnumerable<LinkEntity>? Links
    {
        get => (IEnumerable<LinkEntity>?)GetValue(LinksProperty);
        set => SetValue(LinksProperty, value);
    }

    public static readonly DependencyProperty LinksProperty = DependencyProperty.Register(
        nameof(Links), typeof(IEnumerable<LinkEntity>), typeof(GraphCanvas), new PropertyMetadata(null, OnInputChanged));

    public GraphCanvas()
    {
        InitializeComponent();
        Loaded += (_, _) => RenderGraph();
        SizeChanged += (_, _) => RenderGraph();
    }

    private static void OnInputChanged(DependencyObject d, DependencyPropertyChangedEventArgs e)
    {
        if (d is GraphCanvas graph)
        {
            graph.RenderGraph();
        }
    }

    private void RenderGraph()
    {
        GraphRoot.Children.Clear();
        _nodes.Clear();

        var cards = Cards?.ToList() ?? [];
        var links = Links?.ToList() ?? [];

        if (cards.Count == 0 || ActualWidth <= 0)
        {
            return;
        }

        var radius = Math.Min(ActualWidth, ActualHeight) / 2.7;
        var center = new Point(ActualWidth / 2, ActualHeight / 2);

        for (var i = 0; i < cards.Count; i++)
        {
            var angle = 2 * Math.PI * i / cards.Count;
            if (!_positions.ContainsKey(cards[i].Id))
            {
                _positions[cards[i].Id] = new Point(center.X + radius * Math.Cos(angle), center.Y + radius * Math.Sin(angle));
            }

            var p = _positions[cards[i].Id];
            var node = BuildNode(cards[i]);
            Canvas.SetLeft(node, p.X);
            Canvas.SetTop(node, p.Y);
            GraphRoot.Children.Add(node);
            _nodes[cards[i].Id] = node;
        }

        foreach (var link in links)
        {
            if (!_positions.TryGetValue(link.FromCardId, out var from) || !_positions.TryGetValue(link.ToCardId, out var to))
            {
                continue;
            }

            var line = new Line
            {
                X1 = from.X + 70,
                Y1 = from.Y + 22,
                X2 = to.X + 70,
                Y2 = to.Y + 22,
                Stroke = new SolidColorBrush((Color)ColorConverter.ConvertFromString("#475569")),
                StrokeThickness = 1.5
            };
            GraphRoot.Children.Insert(0, line);
        }
    }

    private Border BuildNode(CardEntity card)
    {
        var border = new Border
        {
            Width = 140,
            Height = 44,
            CornerRadius = new CornerRadius(10),
            Background = new SolidColorBrush((Color)ColorConverter.ConvertFromString(card.ColorHex)),
            Child = new TextBlock
            {
                Text = card.Title,
                VerticalAlignment = VerticalAlignment.Center,
                HorizontalAlignment = HorizontalAlignment.Center,
                Foreground = Brushes.White,
                FontWeight = FontWeights.SemiBold,
                TextTrimming = TextTrimming.CharacterEllipsis
            },
            Tag = card.Id
        };

        border.MouseLeftButtonDown += OnNodeDown;
        border.MouseMove += OnNodeMove;
        border.MouseLeftButtonUp += OnNodeUp;
        return border;
    }

    private void OnNodeDown(object sender, MouseButtonEventArgs e)
    {
        _dragNode = sender as Border;
        _dragStart = e.GetPosition(GraphRoot);
        _isDragging = true;
        _dragNode?.CaptureMouse();
    }

    private void OnNodeMove(object sender, MouseEventArgs e)
    {
        if (!_isDragging || _dragNode is null) return;

        var current = e.GetPosition(GraphRoot);
        var dx = current.X - _dragStart.X;
        var dy = current.Y - _dragStart.Y;

        var left = Canvas.GetLeft(_dragNode) + dx;
        var top = Canvas.GetTop(_dragNode) + dy;
        Canvas.SetLeft(_dragNode, left);
        Canvas.SetTop(_dragNode, top);
        if (_dragNode.Tag is Guid id)
        {
            _positions[id] = new Point(left, top);
        }

        _dragStart = current;
    }

    private void OnNodeUp(object sender, MouseButtonEventArgs e)
    {
        _isDragging = false;
        _dragNode?.ReleaseMouseCapture();
        _dragNode = null;
    }
}
