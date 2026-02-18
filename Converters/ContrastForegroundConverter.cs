using System.Globalization;
using System.Windows.Data;
using System.Windows.Media;

namespace WorldArchive.Converters;

public class ContrastForegroundConverter : IValueConverter
{
    public object Convert(object value, Type targetType, object parameter, CultureInfo culture)
    {
        if (value is null)
        {
            return Brushes.White;
        }

        try
        {
            var color = value switch
            {
                Color c => c,
                SolidColorBrush brush => brush.Color,
                string hex when !string.IsNullOrWhiteSpace(hex) => (Color)ColorConverter.ConvertFromString(hex),
                _ => Colors.Transparent
            };

            var luminance = (0.2126 * color.R + 0.7152 * color.G + 0.0722 * color.B) / 255.0;
            return luminance > 0.58 ? Brushes.Black : Brushes.White;
        }
        catch
        {
            return Brushes.White;
        }
    }

    public object ConvertBack(object value, Type targetType, object parameter, CultureInfo culture)
        => Binding.DoNothing;
}
