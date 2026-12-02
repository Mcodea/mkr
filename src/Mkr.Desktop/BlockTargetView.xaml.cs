using System.Globalization;
using System.Windows;
using System.Windows.Controls;
using Mkr.Core;

namespace Mkr.Desktop;

/// <summary>Collects the installation values a PID_INT or PID_Compact conversion needs. Nothing is pre-filled or guessed.</summary>
public partial class BlockTargetView : UserControl, IStepView
{
    private static readonly string[] CompactVersions = { "V2.0", "V2.1", "V2.2", "V2.3", "V2.4", "V3.0" };
    private readonly IdentificationWorkspace _workspace;
    private readonly IdentificationStudy _model;
    private readonly PiStudy _tuning;
    private readonly CancellationTokenSource _lifetime = new();

    private long _inputRevision;

    public event EventHandler? CloseRequested;
    public bool ShowClose { set => CloseButton.Visibility = value ? Visibility.Visible : Visibility.Collapsed; }
    public void Cancel() => _lifetime.Cancel();
    private void CloseView(object sender, RoutedEventArgs args) => CloseRequested?.Invoke(this, EventArgs.Empty);

    internal BlockTargetView(IdentificationWorkspace workspace, IdentificationStudy model, PiStudy tuning)
    {
        InitializeComponent();
        _workspace = workspace;
        _model = model;
        _tuning = tuning;
        foreach (var version in CompactVersions) Version.Items.Add(version);
        foreach (var field in new[] { PvSpan, MvSpan, Ts, PercentPerUnit, Firmware })
            field.TextChanged += (_, _) => InvalidateValues();
        Version.SelectionChanged += (_, _) => InvalidateValues();
        Cpu.SelectionChanged += (_, _) => InvalidateValues();
    }

    private string? Block => (BlockChoice.SelectedItem as ComboBoxItem)?.Tag as string;

    private void BlockChanged(object sender, SelectionChangedEventArgs args)
    {
        IntPanel.Visibility = Block == "PID_INT" ? Visibility.Visible : Visibility.Collapsed;
        CompactPanel.Visibility = Block == "PID_Compact" ? Visibility.Visible : Visibility.Collapsed;
        Compute.IsEnabled = Block is not null;
        InvalidateValues();
    }

    private void InvalidateValues()
    {
        _inputRevision++;
        Values.Text = "";
        Status.Text = "";
    }

    private static bool TryNumber(string text, out double value) =>
        double.TryParse(text, NumberStyles.Float, CultureInfo.CurrentCulture, out value) && double.IsFinite(value) && value > 0;

    private bool TryInstallation(out Dictionary<string, object> values, out string errorKey)
    {
        errorKey = "cs.renseignez_toutes_les_valeurs_demandees";
        values = new Dictionary<string, object>();
        if (Block == "PID_INT")
        {
            if (!TryNumber(PvSpan.Text, out var pv) || !TryNumber(MvSpan.Text, out var mv) || !TryNumber(Ts.Text, out var ts)) return false;
            values["pvSpan"] = pv; values["mvSpan"] = mv; values["tsSeconds"] = ts;
            return true;
        }
        if (Version.SelectedItem is not string version || !TryNumber(PercentPerUnit.Text, out var percent)) return false;
        values["version"] = version; values["outputPercentPerMvUnit"] = percent;
        var cpu = (Cpu.SelectedItem as ComboBoxItem)?.Tag as string;
        var firmware = Firmware.Text.Trim();
        if (string.IsNullOrEmpty(cpu) != (firmware.Length == 0))
        {
            errorKey = "block.incomplete_cpu_firmware";
            return false;
        }
        if (!string.IsNullOrEmpty(cpu))
        {
            values["cpuFamily"] = cpu;
            values["firmware"] = firmware;
        }
        return true;
    }

    private async void Calculate(object sender, RoutedEventArgs args)
    {
        if (Block is not { } block) return;
        InvalidateValues();
        var revision = _inputRevision;
        if (!TryInstallation(out var installation, out var errorKey))
        {
            Status.Text = Loc.T(errorKey);
            return;
        }
        var token = _lifetime.Token;
        try
        {
            var sections = new List<string>();
            var hasValues = false;
            foreach (var (simc, label) in new[] { (false, Loc.T("cs.lambda_dahlin")), (true, "SIMC") })
            {
                var result = await _workspace.ConvertToBlockAsync(_model, _tuning, simc, block, installation, token);
                token.ThrowIfCancellationRequested();
                if (revision != _inputRevision) return;
                hasValues |= result.Settings is not null;
                sections.Add(result.Settings is { } settings ? settings.Describe(label) : $"{label} : {result.RefusalText}");
            }
            Values.Text = string.Join("\n──────────\n\n", sections);
            Status.Text = Loc.T(hasValues ? "cs.valeurs_affichees_non_qualifiees" : "block.no_converted_values");
        }
        catch (OperationCanceledException) when (token.IsCancellationRequested) { }
        catch (Exception error) { if (revision == _inputRevision) Status.Text = error.Message; }
    }
}
