using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using WorldArchive.App.Models;
using WorldArchive.App.ViewModels;

namespace WorldArchive.App;

public partial class MainWindow : Window
{
    public MainWindow()
    {
        InitializeComponent();
        DataContext = (MainViewModel)FindResource("MainVm");
    }

    private MainViewModel Vm => (MainViewModel)DataContext;

    private void Close_Click(object sender, RoutedEventArgs e) => Close();

    private void Minimize_Click(object sender, RoutedEventArgs e) => WindowState = WindowState.Minimized;

    private void Restore_Click(object sender, RoutedEventArgs e)
    {
        WindowState = WindowState == WindowState.Maximized ? WindowState.Normal : WindowState.Maximized;
    }

    private void TitleBar_MouseDown(object sender, MouseButtonEventArgs e)
    {
        if (e.ChangedButton == MouseButton.Left)
        {
            DragMove();
        }
    }

    private void WorldCard_MouseDown(object sender, MouseButtonEventArgs e)
    {
        if (sender is Border { DataContext: WorldEntity world })
        {
            Vm.SelectWorldCommand.Execute(world);
        }
    }

    private void EnterSubmit_KeyDown(object sender, KeyEventArgs e)
    {
        if (e.Key == Key.Enter)
        {
            Vm.EnterKeyCommand.Execute(null);
        }
    }

    private void OpenStoreTab_Click(object sender, RoutedEventArgs e) => Vm.ActiveTab = "Хранилище";

    private void OpenCardsTab_Click(object sender, RoutedEventArgs e) => Vm.ActiveTab = "Карточки";

    private void OpenSearchTab_Click(object sender, RoutedEventArgs e) => Vm.ActiveTab = "Поиск";

    private void OpenGraphTab_Click(object sender, RoutedEventArgs e) => Vm.ActiveTab = "Связи";

    private void OpenSettingsTab_Click(object sender, RoutedEventArgs e) => Vm.ActiveTab = "Настройки";
}
