using System.Globalization;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace Mkr.Core;

public sealed record BlockTime(double Seconds, string Iec);

/// <summary>PIDFF parameters that follow from a MKR tuning (mixed structure). Names are the Control Expert names.</summary>
public sealed record PidffValues(double Kp, BlockTime Ti, BlockTime Td, double? Kd,
    [property: JsonPropertyName("rev_dir")] bool RevDir,
    [property: JsonPropertyName("mix_par")] bool MixPar,
    [property: JsonPropertyName("pv_dev")] bool PvDev);

public sealed record DocumentedEquation(int Page, string Name, string Text);

public sealed record BlockSource(string Document, string Edition, string? Library, string Block, string? LibraryVersion = null);

/// <summary>
/// Documentary conversion of a MKR tuning to a manufacturer block. It is NEVER qualified and never ready to load:
/// qualification needs the bench tests on the real controller and software version (AGENTS.md §7).
/// </summary>
public sealed record BlockConversion(string Block, string Structure, string Qualification, bool ReadyToLoad,
    BlockSource Source, PidffValues Parameters, Dictionary<string, JsonElement> Neutral, string[] ToDetermine,
    DocumentedEquation[] Equations, string[] Warnings)
{
    private static string Text(double value) => value.ToString("G6", CultureInfo.CurrentCulture);

    public string Describe(string methodLabel, string mvUnit, string pvUnit)
    {
        var p = Parameters;
        var text = new StringBuilder();
        text.AppendLine($"{Block} · structure {(Structure == "mixed" ? "mixte (mix_par = 0)" : Structure)} · {methodLabel}");
        text.AppendLine("NON QUALIFIÉ : valeurs documentaires à relire et à saisir à la main. Aucune n'est prête à charger.");
        text.AppendLine();
        text.AppendLine($"kp = {Text(p.Kp)} {mvUnit}/{pvUnit}");
        text.AppendLine($"ti = {p.Ti.Iec}  ({Text(p.Ti.Seconds)} s)");
        text.AppendLine(p.Td.Seconds > 0 ? $"td = {p.Td.Iec}  ({Text(p.Td.Seconds)} s) · kd = {Text(p.Kd!.Value)}"
                                         : "td = T#0ms (pas d'action dérivée)");
        text.AppendLine($"rev_dir = {(p.RevDir ? "1" : "0")}  " + (p.RevDir
            ? "(un écart positif mesure − consigne donne une sortie supérieure : gain du procédé négatif)"
            : "(un écart positif mesure − consigne donne une sortie inférieure : gain du procédé positif)"));
        text.AppendLine($"mix_par = 0 · pv_dev = {(p.PvDev ? "1" : "0")} (dérivée sur la mesure)");
        text.AppendLine();
        text.AppendLine("À mettre à leur valeur neutre : ovs_att = 0, dband = 0, ff_sup = ff_inf, outbias = 0, en_rcpy = 0.");
        text.AppendLine("À déterminer sur l'installation : " + string.Join(", ", ToDetermine) + ".");
        text.AppendLine();
        text.AppendLine("Références (" + Source.Document + ", édition " + Source.Edition + ") :");
        foreach (var equation in Equations) text.AppendLine($"  p. {equation.Page} · {equation.Name} : {equation.Text}");
        text.AppendLine();
        text.AppendLine("Réserves :");
        foreach (var warning in Warnings) text.AppendLine("  · " + Warning(warning));
        return text.ToString();
    }

    private static string Warning(string code) => code switch
    {
        "integral_uses_current_deviation" => Loc.T("blk.g1.integral_uses_current_deviation"),
        "label_inconsistency_rev_dir" => Loc.T("blk.g1.label_inconsistency_rev_dir"),
        "sampled_behaviour_unqualified" => Loc.T("blk.g1.sampled_behaviour_unqualified"),
        "time_rounded_to_milliseconds" => Loc.T("blk.g1.time_rounded_to_milliseconds"),
        "hardware_compatibility_not_verified" => Loc.T("core.hardware_compatibility_not_verified"),
        _ => UserCodes.Describe(code)
    };
}

public sealed record BlockConversionResult(bool Converted, string? Reason, BlockConversion? Conversion)
{
    public string RefusalText => Reason switch
    {
        "conversion_parallel_undocumented" => Loc.T("blk.g2.conversion_parallel_undocumented"),
        "conversion_kd_below_one" => Loc.T("blk.g2.conversion_kd_below_one"),
        "conversion_filter_required" => Loc.T("blk.g2.conversion_filter_required"),
        "conversion_time_resolution" => Loc.T("blk.g2.conversion_time_resolution"),
        "conversion_time_range" => Loc.T("blk.g2.conversion_time_range"),
        "conversion_parameters" => Loc.T("blk.g2.conversion_parameters"),
        "no_verified_adapter" => Loc.T("blk.g2.no_verified_adapter"),
        _ => "Conversion refusée : " + Reason
    };
}


/// <summary>
/// Documentary conversion to a block other than PIDFF (PID_INT, PID_Compact). Parameters keep the manufacturer's names;
/// like every conversion it is NEVER qualified and never ready to load.
/// </summary>
public sealed record BlockSettings(string Block, string Structure, string Qualification, bool ReadyToLoad, BlockSource Source,
    Dictionary<string, JsonElement> Parameters, string[] ToDetermine, DocumentedEquation[] Equations, string[] Warnings)
{
    public string Describe(string methodLabel)
    {
        var text = new StringBuilder();
        text.AppendLine($"{Block} · {methodLabel}");
        text.AppendLine("NON QUALIFIÉ : valeurs documentaires à relire et à saisir à la main. Aucune n'est prête à charger.");
        text.AppendLine();
        foreach (var (name, value) in Parameters)
            if (value.ValueKind != JsonValueKind.Object) text.AppendLine($"{name} = {Format(value)}");
        text.AppendLine();
        text.AppendLine("À déterminer sur l'installation : " + string.Join(", ", ToDetermine) + ".");
        text.AppendLine();
        text.AppendLine("Références (" + Source.Document + ", édition " + Source.Edition + (Source.LibraryVersion is { } v ? ", " + v : "") + ") :");
        foreach (var equation in Equations) text.AppendLine($"  p. {equation.Page} · {equation.Name} : {equation.Text}");
        text.AppendLine();
        text.AppendLine("Réserves :");
        foreach (var warning in Warnings) text.AppendLine("  · " + Warning(warning));
        return text.ToString();
    }

    private static string Format(JsonElement value) => value.ValueKind switch
    {
        JsonValueKind.Number => value.GetDouble().ToString("G6", CultureInfo.CurrentCulture),
        JsonValueKind.True => "TRUE",
        JsonValueKind.False => "FALSE",
        _ => value.ToString()
    };

    private static string Warning(string code) => code switch
    {
        "integral_uses_current_deviation" => Loc.T("blk.g3.integral_uses_current_deviation"),
        "task_period_multiple" => Loc.T("blk.g3.task_period_multiple"),
        "integer_arithmetic_unqualified" => Loc.T("blk.g3.integer_arithmetic_unqualified"),
        "document_inconsistencies" => Loc.T("blk.g3.document_inconsistencies"),
        "register_rounding" => Loc.T("blk.g3.register_rounding"),
        "limits_and_antiwindup_unqualified" => Loc.T("blk.g3.limits_and_antiwindup_unqualified"),
        "output_in_percent" => Loc.T("blk.g3.output_in_percent"),
        "dead_zone_set_to_zero" => Loc.T("blk.g3.dead_zone_set_to_zero"),
        "sampled_behaviour_unqualified" => Loc.T("blk.g3.sampled_behaviour_unqualified"),
        "hardware_compatibility_not_verified" => Loc.T("core.hardware_compatibility_not_verified"),
        _ => UserCodes.Describe(code)
    };
}

public sealed record BlockSettingsResult(bool Converted, string? Reason, BlockSettings? Settings)
{
    public string RefusalText => Reason switch
    {
        "conversion_derivative_undocumented" => Loc.T("blk.g4.conversion_derivative_undocumented"),
        "conversion_range" => Loc.T("blk.g4.conversion_range"),
        "conversion_version" => Loc.T("blk.g4.conversion_version"),
        "conversion_hardware_incompatible" => Loc.T("blk.g4.conversion_hardware_incompatible"),
        "conversion_filter_required" => Loc.T("blk.g4.conversion_filter_required"),
        "conversion_parameters" => Loc.T("blk.g4.conversion_parameters"),
        "no_verified_adapter" => Loc.T("blk.g4.no_verified_adapter"),
        _ => "Conversion refusée : " + Reason
    };
}
