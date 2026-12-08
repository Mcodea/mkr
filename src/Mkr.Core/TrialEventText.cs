using System.Globalization;
using System.Text.Json;

namespace Mkr.Core;

/// <summary>Readable text of trial events (ADR 0014). The stored kind and JSON detail stay technical and chained; only the display is localised.</summary>
public static class TrialEventText
{
    public static string Label(string kind) => TrialEventKinds.All.Contains(kind) ? Loc.T("trial.kind." + kind) : Loc.T("trial.kind.unknown");

    /// <summary>Detail as "field: value; …" with localised field names; a detail that is not a JSON object is shown as is (never hidden).</summary>
    public static string Describe(string detail)
    {
        try
        {
            using var document = JsonDocument.Parse(detail);
            if (document.RootElement.ValueKind != JsonValueKind.Object) return detail;
            return string.Join("; ", document.RootElement.EnumerateObject().Select(p => $"{FieldName(p.Name)} : {Value(p.Value)}"));
        }
        catch (JsonException) { return detail; }
    }

    private static string FieldName(string key)
    {
        var text = Loc.T("trial.f." + key);
        return text == "trial.f." + key ? key : text;
    }

    private static string Known(string text)
    {
        var localised = Loc.T("trial.v." + text);
        return localised == "trial.v." + text ? text : localised;
    }

    private static string Value(JsonElement value) => value.ValueKind switch
    {
        JsonValueKind.True => Loc.T("trial.f.yes"),
        JsonValueKind.False => Loc.T("trial.f.no"),
        JsonValueKind.Number => value.GetDouble().ToString("R", CultureInfo.InvariantCulture),
        JsonValueKind.String => Known(value.GetString() ?? ""),
        JsonValueKind.Null => "—",
        _ => value.GetRawText()
    };
}
