namespace Mkr.Core;

/// <summary>
/// Plain-language text of the technical codes the engine publishes (warnings, refusal reasons, causes). The code itself stays in the engine reports,
/// the study file and the expert logs; the user sees a sentence that says what happened, what follows and, when one exists, what to do.
/// A code without text never reaches the screen as a bare identifier: <see cref="Describe"/> returns a neutral sentence that keeps the reference
/// so that the case can be reported, and the gap is traced (a test lists every code the engine can publish).
/// </summary>
public static class UserCodes
{
    /// <summary>Code without its optional argument (« blocking_estimation_warning:a,b » → « blocking_estimation_warning »).</summary>
    public static string Base(string code)
    {
        var colon = code.IndexOf(':');
        var core = colon < 0 ? code : code[..colon];
        return core.StartsWith("performance_simulation_failed_", StringComparison.Ordinal) ? "performance_simulation_failed" : core;     // suffix = which tuning
    }

    public static string Key(string code) => "code." + Base(code);

    public static bool HasText(string code) => Loc.T(Key(code)) != Key(code);

    /// <summary>The sentence for a code; never the bare code.</summary>
    public static string Describe(string code)
    {
        if (HasText(code)) return Loc.T(Key(code));
        System.Diagnostics.Trace.TraceWarning("untranslated_code {0}", Base(code));
        return Loc.T("code.unknown", Base(code));
    }

    /// <summary>Several codes, one sentence each, in the order published.</summary>
    public static IEnumerable<string> DescribeAll(IEnumerable<string>? codes) => (codes ?? []).Select(Describe);
}
