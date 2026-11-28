namespace Mkr.Core;

/// <summary>A run of rows (data rows of the original file, 0 = first row after the header) where a signal sits exactly on its observed maximum or minimum.</summary>
public sealed record SaturationInterval(string Side, double Level, int FromRow, int ToRow);

/// <summary>Result of the engine's automatic signal diagnosis (ADR 0010). Read-only: nothing is removed or altered. Rows are the ORIGINAL data rows.</summary>
public sealed record SignalDiagnosis(string AlgorithmVersion, bool SaturationAssessable, double SaturatedFraction, IReadOnlyList<SaturationInterval> SaturationIntervals,
    IReadOnlyList<int> PossibleDropoutRows, int DuplicateTimestamps, int TimestampSteps, bool ClockCoarserThanSampling, int TotalRows, int UsedRows, int MissingOrInvalidRows);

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
        if (diagnosis.SaturationIntervals.Count > 0)
        {
            var percent = (100 * diagnosis.SaturatedFraction).ToString("0.#", System.Globalization.CultureInfo.CurrentCulture);
            findings.Add(new DiagnosisFinding("saturation",
                Loc.T(measured ? "core.diag_mesure_saturee" : "core.diag_commande_saturee", percent, diagnosis.SaturationIntervals.Count),
                Loc.T("core.diag_action_saturation")));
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
