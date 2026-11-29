namespace Mkr.Core;

/// <summary>
/// ONE plain conclusion for the whole project, from what is actually stored (the same facts as the journey): never a threshold, never a safety authorisation.
/// The model-based branches reuse <see cref="Advisor"/>; before any study it only says what the next data step is. Texts are localised here, codes stay stable.
/// </summary>
public static class ProjectAdvice
{
    public static AdvisorResult Conclude(ProjectFacts facts)
    {
        if (facts.ObsoleteModels > 0)
            return new AdvisorResult(AdvisorConclusion.ResultObsoleteRecompute, "obsolete_facet_changed", "recompute_identification");
        if (facts.AcceptedModels > 0)
            return Advisor.Conclude(new ConclusionInput(null, DataSufficiency.Sufficient, ModelVerdict.Accepted, TuningVerdict.NotComputed, new RecourseOptions(false, false, false)));
        if (facts.Studies > 0)       // studies exist but the validation gate refused them all: look for a way out before refusing for good
            return Advisor.Conclude(new ConclusionInput(null, DataSufficiency.Unknown, ModelVerdict.RefusedNotRepresentative, TuningVerdict.NotComputed, new RecourseOptions(true, false, true)));
        if (facts.Imports > 0)
            return new AdvisorResult(AdvisorConclusion.DataSufficient, "data_imported", "diagnose_then_identify");
        return new AdvisorResult(AdvisorConclusion.DataSufficient, "start", "import_or_acquire_data");
    }

    /// <summary>"Conclusion : …. Pourquoi : …. À faire : …." in the user's language ; empty only if a code has no text (a test forbids it).</summary>
    public static string Describe(AdvisorResult result) =>
        Loc.T("core.advisor_phrase", Loc.T("core.advisor_titre_" + result.Conclusion), Loc.T("core.advisor_pourquoi_" + result.Explanation), Loc.T("core.advisor_action_" + result.Action));

    public static readonly string[] ExplanationCodes = ["obsolete_facet_changed", "obsolete_upstream", "data_insufficient", "model_not_representative", "uncertainty_too_high", "tuning_unstable",
        "robustness_insufficient", "tuning_recommended", "model_accepted", "data_sufficient", "start", "data_imported"];

    public static readonly string[] ActionCodes = ["recompute", "recompute_identification", "recompute_tuning", "rerun_simulation", "reconvert_block", "regenerate_report", "run_complementary_trial",
        "try_alternative_model", "use_more_robust_tuning", "no_recommendation_possible", "review_data_and_assumptions", "simulate_then_validate", "compute_tuning", "identify_model",
        "import_or_acquire_data", "diagnose_then_identify"];
}
