namespace Mkr.Core;

/// <summary>A run of rows (data rows of the original file, 0 = first row after the header) where a signal sits exactly on its observed maximum or minimum.</summary>
public sealed record SaturationInterval(string Side, double Level, int FromRow, int ToRow, string Status = SaturationStatus.Confirmed);

/// <summary>State of a stay at a physical limit (algorithm 1.2.0): never assumed normal without evidence, nothing is removed.</summary>
public static class SaturationStatus
{
    public const string Confirmed = "confirmed", NormalInitial = "normal_initial", Indeterminate = "indeterminate";
}

/// <summary>Result of the engine's automatic signal diagnosis (ADR 0010). Read-only: nothing is removed or altered. Rows are the ORIGINAL data rows.</summary>
public sealed record SignalDiagnosis(string AlgorithmVersion, bool SaturationAssessable, double SaturatedFraction, IReadOnlyList<SaturationInterval> SaturationIntervals,
    IReadOnlyList<int> PossibleDropoutRows, int DuplicateTimestamps, int TimestampSteps, bool ClockCoarserThanSampling, int TotalRows, int UsedRows, int MissingOrInvalidRows,
    IReadOnlyDictionary<string, double>? FractionByStatus = null)
{
    /// <summary>Share of the used samples whose stay has this status. Without the engine's breakdown (older algorithm) every stay counts as confirmed.</summary>
    public double FractionOf(string status) => FractionByStatus is { } shares ? shares.GetValueOrDefault(status) : status == SaturationStatus.Confirmed ? SaturatedFraction : 0;

    public int CountOf(string status) => SaturationIntervals.Count(i => i.Status == status);
}

/// <summary>One finding for the user: a stable code (tests, localisation keys), the explanation and the action to take. Never a verdict of « fit for use ».</summary>
public sealed record DiagnosisFinding(string Code, string Explanation, string Action);

/// <summary>
/// Turns the diagnosis into plain findings. No threshold is asked from the user and none is invented here: a finding exists as soon as the engine reports the fact
/// (a plateau of at least 3 samples, a jump-reached extreme, a duplicated timestamp). The wording distinguishes a command (saturation) from a measurement (stuck or saturated sensor).
/// </summary>
public static class DiagnosisFindings
{
    public static IReadOnlyList<DiagnosisFinding> Evaluate(SignalDiagnosis diagnosis, string role)
    {
        var measured = role is "PV" or "CV";
        var findings = new List<DiagnosisFinding>();
        if (diagnosis.CountOf(SaturationStatus.Confirmed) > 0)
        {
            var percent = (100 * diagnosis.FractionOf(SaturationStatus.Confirmed)).ToString("0.#", System.Globalization.CultureInfo.CurrentCulture);
            findings.Add(new DiagnosisFinding("saturation",
                Loc.T(measured ? "core.diag_mesure_saturee" : "core.diag_commande_saturee", percent, diagnosis.CountOf(SaturationStatus.Confirmed)),
                Loc.T("core.diag_action_saturation")));
        }
        // A stay that begins with the window is neither dismissed as a normal baseline nor declared a saturation: the user is told, and nothing is removed.
        if (diagnosis.CountOf(SaturationStatus.Indeterminate) > 0)
        {
            var percent = (100 * diagnosis.FractionOf(SaturationStatus.Indeterminate)).ToString("0.#", System.Globalization.CultureInfo.CurrentCulture);
            findings.Add(new DiagnosisFinding("saturation_indeterminate",
                Loc.T("core.diag_limite_indeterminee", percent, diagnosis.CountOf(SaturationStatus.Indeterminate)), Loc.T("core.diag_action_limite_indeterminee")));
        }
        if (measured && diagnosis.PossibleDropoutRows.Count > 0)
            findings.Add(new DiagnosisFinding("sensor_dropout_possible",
                Loc.T("core.diag_perte_capteur", diagnosis.PossibleDropoutRows.Count), Loc.T("core.diag_action_perte_capteur")));
        if (diagnosis.ClockCoarserThanSampling)
            findings.Add(new DiagnosisFinding("clock_coarser_than_sampling",
                Loc.T("core.diag_horloge_grossiere", diagnosis.DuplicateTimestamps, Math.Max(1, diagnosis.TimestampSteps)), Loc.T("core.diag_action_horloge")));
        return findings;
    }
}
