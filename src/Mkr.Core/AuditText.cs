namespace Mkr.Core;

/// <summary>Readable label of an audit-log action. The technical identifier stays in the stored entry and in the exported file (chained hash); only the display changes.</summary>
public static class AuditText
{
    public static string Label(string action)
    {
        var key = "audit." + action.Replace('.', '_');
        var text = Loc.T(key);
        return text == key ? Loc.T("audit.unknown", action) : text;
    }
}
