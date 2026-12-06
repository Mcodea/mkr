namespace Mkr.Core;

public enum ModelFamily { FOPDT, SOPDT, Integrateur, BroidaFOPDT, IntegrateurInertie }

public sealed record StepColumns(string TimeColumn, string MvColumn, string PvColumn);
/// <summary>Inclusive original CSV data-row indices (header excluded).</summary>
public sealed record StepWindow(int RowStart, int RowEnd)
{
    public bool IsValid => RowStart >= 0 && RowEnd > RowStart;
}

public sealed record StepImport(CsvImport Import, StepColumns Columns, StepWindow? Window = null);
public sealed record FitPoint(double Seconds, double Observed, double Predicted);
public sealed record FitDiagnostics(int Samples, double InputStep, double Baseline, double OnsetIntervalSeconds,
    double HorizonSeconds, double Rmse, double Mae, double? RSquared, double? ResidualLagOne, FitPoint[] Points);
public sealed record FitStandardErrors(double Gain, double TauSeconds, double DelaySeconds);
public sealed record BroidaEvidence(double Crossing28Seconds, double Crossing40Seconds,
    double TerminalPv, int TerminalSamples, string TimeOrigin, double[] ThresholdFractions,
    // Added with Broïda 1.2.0 (levels for the chart markers). Optional: studies recorded before it deserialize with null and draw no level lines.
    double? BaselinePv = null, double? Crossing28Pv = null, double? Crossing40Pv = null);

/// <summary>Incertitude par profil de vraisemblance (W8 v2) : intervalle de confiance à 99 % du retard et erreurs-types équivalentes pour la boîte d'incertitude du réglage.</summary>
public sealed record IntegratorUncertainty(string Basis, double[] DelayIntervalSeconds, double GainStandardError, FitStandardErrors EquivalentStandardErrors);

/// <summary>Incertitude de STRUCTURE de l'intégrateur (étude F20, D1) : meilleur ajustement et région de profil à 99 % de l'IPDT ; le réglage guidé juge aussi sur ses sommets (un intégrateur pur
/// n'est pas distinguable d'un intégrateur avec constante de temps sur un essai court). Absent des études enregistrées avant elle (réglage alors présenté comme indicatif).</summary>
public sealed record IntegratorStructure(string Basis, double Gain, double TauSeconds, double DelaySeconds, double GainStandardError, double[] TauIntervalSeconds, double[] DelayIntervalSeconds);

/// <remarks>DelayUncertaintyHalfWidthSeconds (F36b/F36c) : demi-largeur de la boîte de retard issue de la vraisemblance de profil (FOPDT/SOPDT), autour de <see cref="TuningDelaySeconds"/> ; absente (null) des études
/// enregistrées avant elle : le réglage guidé applique alors la boîte antérieure (aucune modification des projets existants).</remarks>
public sealed record IdentificationResult(string AlgorithmVersion, double Gain, double? TauSeconds, double DelaySeconds,
    double? TauLowerSeconds, double? TauUpperSeconds, double DelayUpperSeconds, string[] Warnings,
    FitDiagnostics Training, FitDiagnostics Validation, FitStandardErrors? StandardErrors = null,
    double? SecondTauSeconds = null, BroidaEvidence? BroidaEvidence = null, double[]? DelayIntervalSeconds = null,
    IntegratorUncertainty? Uncertainty = null, IntegratorStructure? Structure = null, double? DelayUncertaintyHalfWidthSeconds = null)
{
    /// <summary>
    /// Conservative delay for tuning: the MV step happened between the last unchanged sample and the first
    /// changed one, so the true delay may exceed the estimate by up to that interval (audit NC-03).
    /// Studies recorded before the interval existed fall back to the training onset interval.
    /// </summary>
    [System.Text.Json.Serialization.JsonIgnore]
    public double TuningDelaySeconds => DelayIntervalSeconds is [_, var upper]
        ? upper : DelaySeconds + Training.OnsetIntervalSeconds;
}

public sealed record IdentificationStudy(Guid Id, Guid TrainingId, Guid ValidationId, StepColumns TrainingColumns,
    StepColumns ValidationColumns, string MvUnit, string PvUnit, double MvTolerance, double PvTolerance,
    DateTimeOffset CalculatedAt, string EngineVersion, IdentificationResult Result, ModelFamily Family = ModelFamily.FOPDT,
    StepWindow? TrainingWindow = null, StepWindow? ValidationWindow = null, ModelComparison? Comparison = null,
    ValidationAssessment? Assessment = null,
    // Versions of the libraries that did the computation (Python, numpy, scipy), recorded with the study for traceability (LOT 1). Optional: studies recorded
    // before it, or computed while the engine could not report them, carry null ("unknown"), never a guessed value.
    string? EngineLibraries = null,
    // Dependencies recorded at calculation time (ADR 0009, LOT 1): optional, null for a study recorded before it ("to verify", never obsolete).
    ResultDependencies? Dependencies = null)
{
    public string Label => $"{Family} · {CalculatedAt.ToLocalTime():g} · {Id.ToString()[..8]}" +
        (Assessment is { Accepted: false, Fitness.IsFitForControl: true } ? " · apte à la régulation (variation estimée)" : IsAcceptedForTuning ? "" : " · refusée");

    /// <summary>
    /// True only when the independent validation trial satisfied declared criteria:
    /// an explicit assessment, or (studies recorded before it existed) a comparison that selected this family.
    /// Tuning and closed-loop simulation are refused otherwise (audit NC-02).
    /// </summary>
    [System.Text.Json.Serialization.JsonIgnore]
    public bool IsAcceptedForTuning => Assessment is { } assessment
        ? assessment.Accepted || assessment.Fitness is { IsFitForControl: true }
        : Comparison?.Selected == Family.ToString();

    public void RequireAcceptedForTuning()
    {
        if (IsAcceptedForTuning) return;
        throw new ModelNotAcceptedException(Assessment is { Reasons.Length: > 0 } a
            ? $"Modèle refusé à la validation indépendante ({string.Join(", ", a.Reasons)}). Aucun réglage ni simulation en boucle fermée ne peut en être déduit."
            : "Cette étude ne comporte aucune décision de validation indépendante. Refaites l’estimation avec des critères de validation.");
    }
}

public sealed class ModelNotAcceptedException(string message) : InvalidOperationException(message);

/// <summary>Decision of the validation gate (engine/validation_gate.py) for one identified model.</summary>
public sealed record ValidationAssessment(string AlgorithmVersion, bool Accepted, string[] Reasons, ComparisonCriteria Criteria, FitnessAssessment? Fitness = null);

/// <summary>Fitness for control estimated AUTOMATICALLY from the two independent trials (study F9b, engine `fitness`): recorded with the study when the historical gate refuses only for a MEASURED model error
/// but a robust tuning exists for the estimated variation. `EstimatedVariation` is a fraction (never typed). Identification quality (the gate) and fitness for control are distinct notions.</summary>
public sealed record FitnessAssessment(string AlgorithmVersion, string State, double EstimatedVariation, double? RelativeError, string? Reason = null)
{
    /// <summary>The variation could not be estimated (engine error, missing swapped fit...): the tuning must NOT be presented as robust.</summary>
    public bool EstimationFailed => State == "estimation_failed";

    public bool IsFitForControl => State == "fit_for_control" && EstimatedVariation > 0 && EstimatedVariation <= 0.5;

    /// <summary>Study F12: the estimated variation also applies to a family the gate accepted (`compatible`) : tuning then uses it, so the uncertainty is never left to the nominal model alone.</summary>
    public bool AppliesVariation => State is "compatible" or "fit_for_control" && EstimatedVariation > 0 && EstimatedVariation <= 0.5;

    /// <summary>Process variation (percent) handed to the guided tuning: the estimated one, never lowered by a smaller value typed by an expert (safety criteria are not bypassed).</summary>
    public double EffectiveVariationPercent(double? expertPercent) => Math.Max(100 * EstimatedVariation, expertPercent ?? 0);
}

public sealed record ModelCandidate(double ValidationRmse, double? ValidationResidualLagOne, string[] RejectionReasons);
public sealed record ComparisonCriteria(double MaximumRmse, double MaximumResidualLagOne);
public sealed record ModelComparison(string? Selected, Dictionary<string, ModelCandidate> Candidates, string Decision,
    string AlgorithmVersion, ComparisonCriteria Criteria, HoldoutTest? HoldoutTest = null);

/// <summary>One discrete-time candidate (ARX or output-error) judged on the independent validation series.</summary>
public sealed record ArxCandidate(int Na, int Nb, int Nk, int Parameters, string Estimator, double ValidationSimulationRmse,
    double? ResidualLagOne, string[] Reasons, bool Accepted);

/// <summary>First-order equivalent (zero-order hold) of an accepted (1,1) candidate, with delta-method standard errors.</summary>
public sealed record ArxFirstOrder(double Gain, double TauSeconds, double DelaySeconds, Dictionary<string, double> StandardErrors);

public sealed record ArxSelected(int Na, int Nb, int Nk, string Estimator, double ValidationSimulationRmse, ArxFirstOrder? FirstOrder);

/// <summary>Result of the ARX / output-error identification (arbitrary excitation, no steady-state start). Refusal carries reasons and actions.</summary>
public sealed record ArxIdentification(string AlgorithmVersion, double SamplePeriodSeconds, string Decision, ArxSelected? Selected,
    IReadOnlyList<ArxCandidate> Candidates, string[]? Reasons = null, string[]? Actions = null)
{
    /// <summary>Operator text: the decision with its evidence, never a tuning. A first-order equivalent is shown only when accepted.</summary>
    public string Describe(string mvUnit, string pvUnit)
    {
        var text = new System.Text.StringBuilder();
        text.AppendLine($"Identification ARX / sortie-erreur · pas d'échantillonnage {SamplePeriodSeconds:G5} s · {Candidates.Count} candidats jugés sur l'essai de validation indépendant.");
        if (Selected is not { } chosen)
        {
            text.AppendLine("REFUS : aucun candidat ne satisfait les critères (" + string.Join(", ", Reasons ?? []) + ").");
            foreach (var action in Actions ?? []) text.AppendLine("  · " + action);
            return text.ToString();
        }
        text.AppendLine($"Modèle retenu : {chosen.Estimator} d'ordre ({chosen.Na},{chosen.Nb}), retard {chosen.Nk} pas ; erreur de simulation libre sur la validation {chosen.ValidationSimulationRmse:G4} {pvUnit}.");
        if (chosen.FirstOrder is { } f)
        {
            text.AppendLine($"Équivalent du premier ordre (maintien d'ordre zéro) : K = {f.Gain:G5} {pvUnit}/{mvUnit} (± {f.StandardErrors.GetValueOrDefault("gain"):G2}) · τ = {f.TauSeconds:G5} s (± {f.StandardErrors.GetValueOrDefault("tauSeconds"):G2}) · θ = {f.DelaySeconds:G5} s (multiple du pas).");
            text.AppendLine("L'exécution est enregistrée comme étude ARX (ADR 0007). Le réglage guidé est possible depuis une étude acceptée du premier ordre (ADR 0008).");
        }
        else text.AppendLine("Second ordre : pas d'équivalent du premier ordre ; MKR ne documente pas de réduction au premier ordre : aucun réglage n'en est déduit.");
        text.AppendLine("Statut : calculé et vérifié sur données synthétiques ; non qualifié sur procédé réel.");
        return text.ToString();
    }
}

/// <summary>A saved ARX / OE run (ADR 0007): inputs, engine version and the full decision, refusals included. Never a tuning.</summary>
public sealed record ArxStudy(Guid Id, Guid TrainingId, Guid ValidationId, StepColumns TrainingColumns, StepColumns ValidationColumns, string MvUnit, string PvUnit,
    double MvTolerance, double MaximumRmse, DateTimeOffset CalculatedAt, string EngineVersion, ArxIdentification Result,
    StepWindow? TrainingWindow = null, StepWindow? ValidationWindow = null)
{
    public bool IsAccepted => Result.Decision == "accepted";
}

/// <summary>Holdout F-test of the validation mean square errors, FOPDT over SOPDT (audit NC-04).</summary>
public sealed record HoldoutTest(double MseRatio, double Critical, double Level);

/// <summary>One family examined by the automatic comparison: measured validation figures (null when the family does not apply to the trial) and its state of evidence
/// (`adequate`, `incompatible` = measured misfit on the independent trial, `insufficient_data` = the data do not allow a conclusion).</summary>
public sealed record FamilyCandidate(string Name, double? ValidationRmse, double? ValidationResidualLagOne, string[] RejectionReasons, string EvidenceState, string[] EvidenceCauses);

/// <summary>Estimated aptitude of one family for control (study F9b), distinct from the identification quality: `compatible` (no rejection reason), `fit_for_control` (a measured model error, but a robust tuning exists for the
/// variation estimated from the independent trials), `insufficient_data` (the data do not allow a conclusion), `unfit` (model error too large or no robust tuning). `EstimatedVariation` is a fraction, never typed by the user.</summary>
public sealed record FamilyFitness(string State, double? RelativeError, double? EstimatedVariation, string? Reason, string? EstimationFailure = null);

/// <summary>Automatic comparison of the plausible families on the independent validation trial (`compare_families`, protocol protocole-comparaison-familles). The conclusion has three states:
/// `supported` (a family is retained), `insufficient_data` (at least one family could not be judged: absence of proof, not proof of incompatibility), `all_incompatible` (every family judged and measured inadequate).</summary>
public sealed record FamilyComparison(string AlgorithmVersion, string Conclusion, string? Selected, string Decision, IReadOnlyList<FamilyCandidate> Candidates, ComparisonCriteria Criteria, HoldoutTest? Test,
    IReadOnlyDictionary<string, FamilyFitness>? Fitness = null, string? FitSelected = null, string? FitConclusion = null)
{
    /// <summary>The persisted form (traceability: the comparison is saved with the study it led to). Families that do not apply to the trial carry no figures and are left out.</summary>
    public ModelComparison ToModelComparison() => new(Selected,
        Candidates.Where(c => c.ValidationRmse is not null).ToDictionary(c => c.Name, c => new ModelCandidate(c.ValidationRmse!.Value, c.ValidationResidualLagOne, c.RejectionReasons)),
        Decision, AlgorithmVersion, Criteria, Test);
}

/// <summary>Criteria proposed from the measured pre-step noise only, before any fit is seen.</summary>
public sealed record CriteriaSuggestion(string AlgorithmVersion, double BaselineNoise, double MaximumRmse,
    double MaximumResidualLagOne, string Basis, double NoiseMultiple);

/// <summary>One open-loop MV step located in a recording; the window is accepted by the estimators.</summary>
public sealed record StepCandidate(int Id, int RowStart, int RowEnd, int StepRow, DateTimeOffset StartUtc, DateTimeOffset EndUtc,
    double MvBefore, double MvAfter, double Amplitude, double PvBaseline, double PvResponse, int PreSamples, int PostSamples,
    double HorizonSeconds, double OnsetIntervalSeconds, bool Settled, double BaselineNoise, string[] Warnings);

public sealed record StepRejection(int StepRow, string Reason);

/// <summary>Two row-disjoint windows (possibly trimmed from the candidates) usable as estimation and validation.</summary>
public sealed record StepPair(int FirstId, int SecondId, double AmplitudeRatio, bool OppositeDirection,
    StepWindow FirstWindow, StepWindow SecondWindow, bool FirstSettled, bool SecondSettled, string[] Notes);

public sealed record StepSearch(string AlgorithmVersion, int SourceRows, StepCandidate[] Candidates,
    StepRejection[] Rejected, StepPair[] Pairs, string? ModeColumn = null, int RowsNotInManual = 0);

/// <summary>
/// Independence of the estimation and validation trials (AGENTS.md §6.3). Two imports with the same bytes are one trial.
/// Two trials of one import are accepted only when both ranges are explicit and share no row.
/// </summary>
public static class TrialIndependence
{
    public static string? Check(ImportSummary training, StepWindow? trainingWindow, ImportSummary validation, StepWindow? validationWindow)
    {
        if (training.Id != validation.Id)
            return training.Sha256 == validation.Sha256 ? "fit_duplicate_source" : null;
        if (trainingWindow is not { IsValid: true } a || validationWindow is not { IsValid: true } b)
            return "fit_same_source_window";
        return a.RowEnd < b.RowStart || b.RowEnd < a.RowStart ? null : "fit_same_source_overlap";
    }
}

/// <summary>One parameter of the stored model against its re-estimation on a new trial.</summary>
public sealed record DriftChange(double Previous, double Current, double RelativeChange, double? StandardError, bool Flagged);

/// <summary>Is a validated FOPDT model still consistent with a new open-loop step? Never changes the stored model.</summary>
public sealed record ModelDriftReport(string AlgorithmVersion, string Verdict, string[] Reasons, string[] DriftedParameters,
    double PredictionRmse, double? ResidualLagOne, double BaselineNoise, Dictionary<string, DriftChange> Changes, string[] Warnings);

public static class ModelDriftText
{
    public static string Describe(this ModelDriftReport report, string mvUnit, string pvUnit)
    {
        var text = new System.Text.StringBuilder();
        text.AppendLine(report.Verdict switch
        {
            "consistent" => "Le modèle reste cohérent avec le nouvel essai.",
            "drift" => "DÉRIVE : le modèle ne décrit plus le nouvel essai ; paramètre(s) changé(s) : " + string.Join(", ", report.DriftedParameters.Select(Name)) + ".",
            "parameter_changed_prediction_acceptable" => "Un paramètre a changé de façon significative, mais le modèle prédit encore le nouvel essai dans le bruit.",
            _ => "Le modèle ne prédit plus le nouvel essai dans le bruit, sans qu'un paramètre seul l'explique (structure ou perturbation)."
        });
        text.AppendLine($"Erreur de prédiction (RMSE) : {report.PredictionRmse:G4} {pvUnit} · bruit mesuré : {report.BaselineNoise:G4} {pvUnit}");
        foreach (var (name, change) in report.Changes)
            text.AppendLine($"  {Name(name)} : {change.Previous:G5} → {change.Current:G5} ({change.RelativeChange:+0.0%;-0.0%}" +
                            (change.StandardError is { } e ? $", erreur-type {e:G3}" : ", erreur-type indisponible") + (change.Flagged ? ") ⚠" : ")"));
        if (report.Reasons.Length > 0) text.AppendLine("Motifs de la porte de validation : " + string.Join(", ", report.Reasons));
        text.AppendLine("Un paramètre n'est signalé que s'il change de plus de trois erreurs-types et au-delà de 10 % (gain), 15 % (constante de temps), 30 % (seconde constante de temps) ou 25 % (retard) . Contrôle validé sur simulations seulement ; il ne modifie pas le modèle enregistré.");
        return text.ToString();
    }

    private static string Name(string key) => key switch { "gain" => "gain (pente pour un intégrateur)", "tauSeconds" => "constante de temps (s)", "secondTauSeconds" => "seconde constante de temps (s)", "delaySeconds" => "retard (s)", _ => key };
}

public interface IIdentificationEngine
{
    /// <summary>Predicts a new step with the stored FOPDT model (same acceptance rule as validation) and re-estimates it alone.</summary>
    Task<ModelDriftReport> CheckModelDriftAsync(ModelFamily family, IdentificationResult model, StepImport trial, double mvTolerance, double pvTolerance,
        ComparisonCriteria criteria, CancellationToken token);

    /// <summary>Lists the identifiable open-loop steps of a long recording (no window on the source).</summary>
    Task<StepSearch> FindStepsAsync(StepImport recording, double mvTolerance, double pvTolerance, CancellationToken token);

    Task<ModelComparison> CompareAsync(StepImport training, StepImport validation, double mvTolerance,
        double pvTolerance, double maximumRmse, double maximumResidualLagOne, CancellationToken token);

    /// <summary>Automatic comparison of at least two plausible families (Integrateur, FOPDT, IntegrateurInertie, SOPDT) on the independent validation trial. Null when the engine cannot do it.</summary>
    Task<FamilyComparison?> CompareFamiliesAsync(StepImport training, StepImport validation, double mvTolerance, double pvTolerance, double maximumRmse, double maximumResidualLagOne,
        IReadOnlyList<string> families, CancellationToken token) => Task.FromResult<FamilyComparison?>(null);

    /// <summary>ARX / output-error identification of open-loop data with any excitation; refuses closed-loop, constant-input and irregularly sampled data.</summary>
    Task<ArxIdentification> IdentifyArxAsync(StepImport training, StepImport validation, double mvTolerance, double maximumRmse, CancellationToken token);

    Task<TrialPreview> PreviewTrialAsync(StepImport trial, CancellationToken token);

    Task<CriteriaSuggestion> SuggestCriteriaAsync(StepImport training, StepImport validation, double mvTolerance,
        double pvTolerance, CancellationToken token);
    Task<(IdentificationResult Result, string EngineVersion)> IdentifyAsync(ModelFamily family, StepImport training, StepImport validation,
        double mvTolerance, double pvTolerance, CancellationToken token);

    /// <summary>Versions of the computing libraries reported by the engine (e.g. "Python 3.12.10 · numpy 2.3.5 · scipy 1.17.0"), or null when it cannot report them.</summary>
    Task<string?> GetEngineLibrariesAsync(CancellationToken token) => Task.FromResult<string?>(null);

    /// <summary>Identifies the model and applies the validation gate on the independent trial.</summary>
    /// <summary>Orientation of a trial BEFORE the identification (acquisition mode, dynamics, data adequacy, plausible families). An aid, never a selection. Null when the engine cannot tell.</summary>
    Task<TrialOrientation?> OrientTrialAsync(StepImport trial, double mvTolerance, CancellationToken token) => Task.FromResult<TrialOrientation?>(null);

    /// <summary>Measured facts (baseline excursion and noise, response) of the two trials, independent of any tolerance, used to EXPLAIN a `fit_baseline` or `fit_response` refusal. Null when the engine cannot tell.</summary>
    Task<IReadOnlyList<TrialRefusalFacts>?> ExplainRefusalAsync(StepImport training, StepImport validation, double mvTolerance, CancellationToken token) =>
        Task.FromResult<IReadOnlyList<TrialRefusalFacts>?>(null);

    Task<(IdentificationResult Result, ValidationAssessment Assessment, string EngineVersion)> AssessAsync(ModelFamily family,
        StepImport training, StepImport validation, double mvTolerance, double pvTolerance,
        ComparisonCriteria criteria, CancellationToken token);
}

public interface IIdentificationStore
{
    IReadOnlyList<IdentificationStudy> ListStudies(Guid projectId);
    void SaveStudy(Guid projectId, IdentificationStudy study);
    IReadOnlyList<ArxStudy> ListArxStudies(Guid projectId);
    void SaveArxStudy(Guid projectId, ArxStudy study);
}
