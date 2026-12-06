using System.Text;

namespace ControlSystem240.DesktopBridge;

internal static class Program
{
    [STAThread]
    private static void Main()
    {
        Encoding.RegisterProvider(CodePagesEncodingProvider.Instance);
        ApplicationConfiguration.Initialize();
        Application.Run(new BridgeForm());
    }
}
