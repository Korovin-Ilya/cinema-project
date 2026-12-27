using System.Runtime.InteropServices;

namespace TaskManagerDesktop;

/// <summary>Small UI helpers shared by the WinForms dialogs.</summary>
internal static class UiHints
{
    private const int EmSetCueBanner = 0x1501;

    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    private static extern IntPtr SendMessage(IntPtr hWnd, int msg, IntPtr wParam, string lParam);

    /// <summary>Shows grey hint text inside an empty TextBox.</summary>
    public static void SetPlaceholder(TextBox box, string text)
    {
        if (string.IsNullOrEmpty(text)) return;
        void Apply() => SendMessage(box.Handle, EmSetCueBanner, (IntPtr)1, text);
        if (box.IsHandleCreated) Apply();
        else box.HandleCreated += (_, _) => Apply();
    }
}
