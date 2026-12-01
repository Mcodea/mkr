using System.Globalization;

namespace Mkr.Core;

/// <summary>Plain-language report of the automatic family comparison: the three states of the conclusion are never merged (absence of proof, demonstrated incompatibility, insufficient data).</summary>
public static class FamilyComparisonText
{
    public static readonly string[] ReasonCodes = ["validation_rmse", "validation_residuals", "parameter_bound", "short_horizon", "fast_pole_resolution", "ill_conditioned", "integrator_validation_tail"];

    /// <summary>One line per family (figures and state of evidence), then the conclusion line. `reason` translates a rejection code (the caller's existing translation).</summary>
    public static IReadOnlyList<string> Describe(FamilyComparison comparison, string pvUnit, Func<string, string> reason)
    {
        var lines = new List<string>();
        foreach (var c in comparison.Candidates)
        {
            var name = OrientationText.FamilyName(c.Name);
            var state = Loc.T("core.cmp_etat_" + c.EvidenceState);
            var figures = c.ValidationRmse is { } rmse
                ? Loc.T("core.cmp_chiffres", rmse.ToString("G5", CultureInfo.CurrentCulture), pvUnit, c.ValidationResidualLagOne?.ToString("G4", CultureInfo.CurrentCulture) ?? "—")
                : Loc.T("core.cmp_non_applicable");
            var causes = c.RejectionReasons.Length == 0 ? "" : " (" + string.Join(", ", c.RejectionReasons.Select(r => r.StartsWith("not_applicable:", StringComparison.Ordinal) ? Loc.T("core.cmp_non_applicable") : reason(r))) + ")";
            lines.Add($"{name} · {figures} · {state}{causes}");
        }
        lines.Add(comparison.Conclusion switch
        {
            "supported" when comparison.Decision == "significantly_better_higher_order" && comparison.Test is { } t =>
                Loc.T("core.cmp_supported_ordre_superieur", OrientationText.FamilyName(comparison.Selected!), t.MseRatio.ToString("G4", CultureInfo.CurrentCulture), t.Critical.ToString("G4", CultureInfo.CurrentCulture), t.Level.ToString("G3", CultureInfo.CurrentCulture)),
            "supported" => Loc.T("core.cmp_supported", OrientationText.FamilyName(comparison.Selected!)),
            "insufficient_data" => Loc.T("core.cmp_insufficient"),
            _ => Loc.T("core.cmp_all_incompatible")
        });
        return lines;
    }
}
