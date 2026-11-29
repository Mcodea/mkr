using System.Globalization;

namespace Mkr.Core;

/// <summary>Facts the engine measured on ONE trial, independent of any tolerance (`suggest_tolerances`): what the baseline and the response really were.</summary>
public sealed record TrialRefusalFacts(string Trial, int BaselineSamples, double BaselineStd, double BaselineExcursion, double GrubbsPValue, double ObservedResponse);

/// <summary>
/// Plain-language explanation of the two refusals an automatician meets most often when identifying (`fit_baseline`, `fit_response`), with the complementary trial that would solve it.
/// It states MEASURED facts and the engine's own rule (the response must exceed 4 times the declared tolerance); it introduces no threshold, proposes no tolerance value
/// and never authorises a step: operating limits and the decision of a qualified operator remain the user's.
/// </summary>
public static class RefusalExplanation
{
    /// <summary>The engine rule (fopdt.read_step): the response after the step must exceed this multiple of the declared output tolerance.</summary>
    public const double ResponseTolerances = 4.0;

    /// <summary>Probability below which a baseline excursion is no longer compatible with ordinary stationary noise (Grubbs 1969, same 1 % convention as the engine).</summary>
    public const double StationaryNoiseLimit = 0.01;

    public static string? Describe(string code, IReadOnlyList<TrialRefusalFacts> facts, double pvTolerance)
    {
        if (facts.Count == 0 || !(pvTolerance > 0) || !double.IsFinite(pvTolerance)) return null;
        var culture = CultureInfo.CurrentCulture;
        if (code == "fit_baseline")
        {
            var worst = facts.OrderByDescending(f => f.BaselineExcursion).First();
            var percent = (100 * worst.GrubbsPValue).ToString("0.#", culture);
            var cause = Loc.T(worst.GrubbsPValue >= StationaryNoiseLimit ? "core.refus_ligne_de_base_bruit" : "core.refus_ligne_de_base_derive", percent);
            return Loc.T("core.refus_ligne_de_base", TrialName(worst.Trial), worst.BaselineExcursion.ToString("G3", culture), pvTolerance.ToString("G3", culture),
                worst.BaselineStd.ToString("G3", culture), worst.BaselineSamples) + " " + cause;
        }
        if (code == "fit_response")
        {
            var weakest = facts.OrderBy(f => f.ObservedResponse).First();
            var required = ResponseTolerances * pvTolerance;
            if (!(weakest.ObservedResponse > 0)) return Loc.T("core.refus_reponse_nulle", TrialName(weakest.Trial));
            var factor = Math.Ceiling(10 * required / weakest.ObservedResponse) / 10;
            return Loc.T("core.refus_reponse", TrialName(weakest.Trial), weakest.ObservedResponse.ToString("G3", culture), required.ToString("G3", culture),
                factor.ToString("0.0", culture));
        }
        return null;
    }

    private static string TrialName(string trial) => Loc.T(trial == "validation" ? "core.essai_de_validation_nom" : "core.essai_d_estimation_nom");
}
