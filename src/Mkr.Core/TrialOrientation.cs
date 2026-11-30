using System.Globalization;

namespace Mkr.Core;

/// <summary>Acquisition mode (open/closed loop) with its level of proof: declared (MANUAL column), probable (clean command step), possible (command not constant), none.</summary>
public sealed record AcquisitionOrientation(string Mode, string Evidence, string Proof);

/// <summary>Dynamics of the process, INDEPENDENT of the acquisition mode: self_regulating needs POSITIVE evidence of a settled tail, never just a non-significant slope.</summary>
public sealed record DynamicsOrientation(string Category, string Reason);

public sealed record AdequacyOrientation(bool ExcitationSufficient, int SamplesAfterStep, double? ResponseOverNoise, double? DeadTimeOverDuration);

public sealed record FamilyOrientation(IReadOnlyList<string> Plausible, string? Primary, IReadOnlyList<string> Advice, string Reason, bool ExaminedBecauseUndetermined = false);

/// <summary>What the engine says about a trial BEFORE the identification (`orient_trial`, protocol protocole-orientation-identification). An aid: nothing is imposed, nothing is a safety authorisation.</summary>
public sealed record TrialOrientation(AcquisitionOrientation Acquisition, DynamicsOrientation Dynamics, AdequacyOrientation? Adequacy, FamilyOrientation Families);

public static class OrientationText
{
    /// <summary>Four plain lines: acquisition mode (with its proof), dynamics (with the reason), data adequacy warnings, families and complementary trial. Every code has a text (a test forbids a leak).</summary>
    public static string Describe(TrialOrientation o)
    {
        var lines = new List<string>
        {
            Loc.T("core.orient_mode", Loc.T("core.orient_mode_" + o.Acquisition.Mode), Loc.T("core.orient_preuve_" + o.Acquisition.Proof), Loc.T("core.orient_evidence_" + o.Acquisition.Evidence)),
            Loc.T("core.orient_dynamique", Loc.T("core.orient_dyn_" + o.Dynamics.Category), Loc.T("core.orient_raison_" + o.Dynamics.Reason))
        };
        if (o.Adequacy is { } a)
        {
            var warnings = new List<string>();
            if (!a.ExcitationSufficient) warnings.Add(Loc.T("core.orient_adequation_excitation"));
            if (a.ResponseOverNoise is { } ratio) warnings.Add(Loc.T("core.orient_adequation_reponse", ratio.ToString("G3", CultureInfo.CurrentCulture)));
            if (a.DeadTimeOverDuration is { } dead && dead > 0.5) warnings.Add(Loc.T("core.orient_adequation_temps_mort", (100 * dead).ToString("0", CultureInfo.CurrentCulture)));
            lines.Add(Loc.T("core.orient_adequation", a.SamplesAfterStep, string.Join(" ", warnings)).TrimEnd());
        }
        var advice = string.Join(" ", o.Families.Advice.Select(code => Loc.T("core.orient_conseil_" + code)));
        var names = string.Join(", ", o.Families.Plausible.Select(FamilyName));
        lines.Add(o.Families.Plausible.Count == 0
            ? Loc.T("core.orient_aucune_famille", advice)
            : o.Families.ExaminedBecauseUndetermined
                ? Loc.T("core.orient_familles_examinees", names, advice)
                : Loc.T("core.orient_familles", names, advice));
        return string.Join(Environment.NewLine, lines);
    }

    /// <summary>Readable family name for the user (the engine uses technical identifiers).</summary>
    public static string FamilyName(string family) => family == "IntegrateurInertie" ? Loc.T("core.famille_integrateur_inertie") : family;

    public static readonly string[] Modes = ["open_loop", "closed_loop", "undetermined"];
    public static readonly string[] Proofs = ["declared", "probable", "possible", "none"];
    public static readonly string[] Evidences = ["declared_manual", "declared_automatic", "no_clean_step", "clean_command_step", "command_not_constant_after_step"];
    public static readonly string[] Categories = ["self_regulating", "integrating", "undetermined"];
    public static readonly string[] Reasons = ["settled_tail", "constant_slope", "closed_loop_response_reflects_the_loop", "no_clean_step", "too_few_samples", "no_significant_response",
        "noise_too_high_to_settle", "slope_not_constant_or_not_settled", "baseline_not_stationary"];
    public static readonly string[] AdviceCodes = ["repeat_in_open_loop_or_use_closed_loop_identification", "apply_a_clean_command_step", "compare_automatically_on_independent_validation",
        "extend_the_trial_to_confirm", "extend_the_trial", "apply_a_larger_step_or_wait_longer", "reduce_measurement_noise", "apply_a_larger_step", "wait_for_a_steady_baseline_before_the_step"];

    /// <summary>Short family hint appended under a refusal when the user's choice contradicts what the end of the trial shows; null otherwise. Never a selection.</summary>
    public static string? FamilyHint(TrialOrientation o, ModelFamily chosen)
    {
        var integratingChosen = chosen == ModelFamily.Integrateur;
        if (o.Acquisition.Mode == "closed_loop") return Loc.T("core.orient_aide_boucle_fermee");
        return o.Dynamics.Category switch
        {
            "integrating" when !integratingChosen => Loc.T("core.aide_famille_integrateur"),
            "self_regulating" when integratingChosen => Loc.T("core.aide_famille_autoregulant"),
            "undetermined" when integratingChosen => Loc.T("core.aide_famille_indetermine"),
            _ => null
        };
    }
}
