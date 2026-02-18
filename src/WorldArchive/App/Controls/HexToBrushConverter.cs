using System.Globalization;
using System.Windows.Data;
using System.Windows.Media;

namespace WorldArchive.App.Controls;

public class HexToBrushConverter : IValueConverter
{
    public object Convert(object value, Type targetType, object parameter, CultureInfo culture)
    {
        try
        {
            return (SolidColorBrush)new BrushConverter().ConvertFromString(value?.ToString() ?? "#334155")!;
        }
        catch
        {
            return Brushes.SlateGray;
        }
    }

    public object ConvertBack(object value, Type targetType, object parameter, CultureInfo culture) => "#334155";
}
