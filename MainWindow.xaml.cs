using System.Windows;
using System.Windows.Input;
using WorldArchive.ViewModels;

namespace WorldArchive;

public partial class MainWindow : Window
{
    public MainWindow()
    {
        InitializeComponent();
        Loaded += MainWindow_Loaded;
        Closing += MainWindow_Closing;
        PreviewKeyDown += MainWindow_PreviewKeyDown;
    }

    private void MainWindow_Loaded(object sender, RoutedEventArgs e)
    {
        if (DataContext is not MainViewModel vm)
        {
            return;
        }

        if (!vm.Settings.OpenMaximized)
        {
            var parts = vm.Settings.PreferredResolution.Split('x');
            if (parts.Length == 2 && double.TryParse(parts[0], out var width) && double.TryParse(parts[1], out var height))
            {
                Width = Math.Max(MinWidth, width);
                Height = Math.Max(MinHeight, height);
            }
        }
        else
        {
            WindowState = WindowState.Maximized;
        }
    }

    private void MainWindow_Closing(object? sender, System.ComponentModel.CancelEventArgs e)
    {
        if (DataContext is MainViewModel vm)
        {
            vm.Persist();
        }
    }

    private void MainWindow_PreviewKeyDown(object sender, KeyEventArgs e)
    {
        if (DataContext is not MainViewModel vm)
        {
            return;
        }

        if (e.Key == Key.Enter)
        {
            if (Keyboard.FocusedElement is System.Windows.Controls.TextBox box && box.AcceptsReturn)
            {
                return;
            }

            if (vm.CurrentPage == AppPage.Storage)
            {
                vm.AddWorldCommand.Execute(null);
                e.Handled = true;
            }
            else if (vm.CurrentPage == AppPage.Cards)
            {
                vm.AddCardCommand.Execute(null);
                e.Handled = true;
            }
        }

        if (e.Key == Key.F && Keyboard.Modifiers == ModifierKeys.Control)
        {
            vm.NavigateCommand.Execute(AppPage.Search.ToString());
            e.Handled = true;
        }

        if (e.Key == Key.S && Keyboard.Modifiers == ModifierKeys.Control)
        {
            vm.SaveCommand.Execute(null);
            e.Handled = true;
        }
    }

    private void TopBar_OnMouseLeftButtonDown(object sender, MouseButtonEventArgs e)
    {
        if (e.ClickCount == 2)
        {
            ToggleMaximize();
            return;
        }

        try
        {
            DragMove();
        }
        catch
        {
            // ignore drag interruption
        }
    }

    private void Minimize_OnClick(object sender, RoutedEventArgs e) => WindowState = WindowState.Minimized;

    private void Maximize_OnClick(object sender, RoutedEventArgs e) => ToggleMaximize();

    private void Close_OnClick(object sender, RoutedEventArgs e) => Close();

    private void ToggleMaximize()
    {
        WindowState = WindowState == WindowState.Maximized ? WindowState.Normal : WindowState.Maximized;
    }
}
