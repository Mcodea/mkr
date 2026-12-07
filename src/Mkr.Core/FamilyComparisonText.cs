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
        lines.AddRange(DescribeFitness(comparison));
        return lines;
    }

    /// <summary>Fitness for control (study F9b), shown apart from the identification quality: one line per family, then the conclusion. Empty when the engine published none.</summary>
    public static IReadOnlyList<string> DescribeFitness(FamilyComparison comparison)
    {
        var lines = new List<string>();
        if (comparison.Fitness is not { } fitness) return lines;
        // Aptitude à la régulation (étude F9b) : notion distincte de la qualité d'identification ci-dessus ; la variation est ESTIMÉE sur les essais indépendants, jamais saisie.
        foreach (var c in comparison.Candidates.Where(c => fitness.ContainsKey(c.Name)))
        {
            var f = fitness[c.Name];
            var variation = f.EstimatedVariation is { } v ? " · " + Loc.T("core.cmp_variation_estimee", (100 * v).ToString("G3", CultureInfo.CurrentCulture)) : "";
            lines.Add($"{Loc.T("core.cmp_aptitude")} · {OrientationText.FamilyName(c.Name)} : {Loc.T("core.cmp_aptitude_" + f.State)}{variation}{Cause(f)}{Actions(f)}");
        }
        lines.Add(comparison.FitConclusion switch
        {
            "supported" => Loc.T("core.cmp_aptitude_retenue", OrientationText.FamilyName(comparison.FitSelected!)),
            "insufficient_data" => Loc.T("core.cmp_aptitude_donnees"),
            _ => Loc.T("core.cmp_aptitude_aucune")
        });
        return lines;
    }

    /// <summary>Plain-language cause the engine named for a family that is not fit (never the bare code). The undecidable states are explained by <see cref="Actions"/>.</summary>
    public static string Cause(FamilyFitness fitness)
    {
        if (fitness.State != "unfit" || fitness.Reason is not { Length: > 0 } reason || reason.StartsWith("blocking_estimation_warning:", StringComparison.Ordinal)) return "";
        if (reason.StartsWith("no_robust_tuning:", StringComparison.Ordinal))
        {
            var inner = reason["no_robust_tuning:".Length..].Split(',', StringSplitOptions.RemoveEmptyEntries).Select(UserCodes.Describe).Distinct();
            return " — " + UserCodes.Describe("no_robust_tuning") + (inner.Any() ? " (" + string.Join(" ", inner) + ")" : "");
        }
        return UserCodes.HasText(reason) ? " — " + UserCodes.Describe(reason) : "";
    }

    /// <summary>Concrete complementary action(s) for a family whose fitness could not be established (never a raised threshold): one per blocking cause the engine named.</summary>
    public static string Actions(FamilyFitness fitness)
    {
        if (fitness.State != "insufficient_data" || fitness.Reason is not { } reason) return "";
        var causes = reason.StartsWith("blocking_estimation_warning:", StringComparison.Ordinal) ? reason["blocking_estimation_warning:".Length..].Split(',') : [reason];
        var actions = causes.Where(c => c.Length > 0).Select(c => Loc.T("core.cmp_action_" + c)).Where(t => !t.StartsWith("core.", StringComparison.Ordinal)).Distinct().ToArray();
        return actions.Length == 0 ? "" : " — " + Loc.T("core.cmp_action_titre") + " " + string.Join(" ; ", actions);
    }
}
