using Mkr.Core;

// Tests of the dependency engine (ADR 0009). Pure logic: runs anywhere. Every scenario states WHAT must be obsolete and what must NOT be.
var failures = 0;
void Check(string name, Func<bool> body)
{
    try
    {
        if (body()) Console.WriteLine("ok    " + name);
        else { failures++; Console.WriteLine("FAIL  " + name); }
    }
    catch (Exception error) { failures++; Console.WriteLine("FAIL  " + name + " : " + error.Message); }
}

var t0 = new DateTimeOffset(2026, 11, 28, 9, 0, 0, TimeSpan.Zero);
ProjectConfiguration Initial() => ProjectConfiguration.Empty
    .Apply(ConfigurationFacet.Dataset, "data-1", t0, "alice").Apply(ConfigurationFacet.SignalMapping, "map-1", t0, "alice")
    .Apply(ConfigurationFacet.UnitsAndConversions, "units-1", t0, "alice")
    .Apply(ConfigurationFacet.Preprocessing, "pre-1", t0, "alice").Apply(ConfigurationFacet.ControlStrategy, "pi-1", t0, "alice")
    .Apply(ConfigurationFacet.ManufacturerBlock, "pidff-1", t0, "alice")
    .Apply(ConfigurationFacet.OperatingLimits, "lim-1", t0, "alice").Apply(ConfigurationFacet.AlgorithmVersions, "algos-1", t0, "alice");

IReadOnlyDictionary<ConfigurationFacet, string> Snapshot(ProjectConfiguration cfg, ResultKind kind) =>
    DependencyRules.FacetsOf(kind).Where(cfg.Current.ContainsKey).ToDictionary(f => f, f => cfg.Current[f]);
var model = Guid.Parse("00000000-0000-0000-0000-000000000001");
var tuning = Guid.Parse("00000000-0000-0000-0000-000000000002");
var simulation = Guid.Parse("00000000-0000-0000-0000-000000000003");
var conversion = Guid.Parse("00000000-0000-0000-0000-000000000004");
var report = Guid.Parse("00000000-0000-0000-0000-000000000005");

// A node whose validation proof is genuinely bound to its revision, data and assumptions.
ResultNode Node(Guid id, ResultKind kind, ProjectConfiguration cfg, Guid[] upstream, bool accepted = true, bool withProof = true, string? revision = null)
{
    var rev = revision ?? $"rev-{id:N}";
    var node = new ResultNode(id, kind, t0, Snapshot(cfg, kind), upstream, rev, "data-fp", "assumptions-fp");
    return withProof ? node with { Proof = ValidationProof.Issue(id, rev, "data-fp", "assumptions-fp", "criteria-1.0", accepted, t0) } : node;
}
IReadOnlyList<ResultNode> Chain(ProjectConfiguration cfg, bool accepted = true) => new[]
{
    Node(model, ResultKind.Model, cfg, Array.Empty<Guid>(), accepted),
    Node(tuning, ResultKind.Tuning, cfg, new[] { model }, accepted),
    Node(simulation, ResultKind.Simulation, cfg, new[] { tuning }, accepted),
    Node(conversion, ResultKind.BlockConversion, cfg, new[] { tuning }, accepted),
    Node(report, ResultKind.Report, cfg, new[] { model, tuning, simulation, conversion }, accepted),
};
HashSet<Guid> ObsoleteAfter(ConfigurationFacet facet, string fingerprint)
{
    var original = Initial();
    var nodes = Chain(original);
    var changed = original.Apply(facet, fingerprint, t0.AddHours(1), "bob", "test");
    return DependencyEngine.Evaluate(changed, nodes.ToArray()).Values.Where(s => s.Status == ResultStatus.Obsolete).Select(s => s.Id).ToHashSet();
}
var everything = new[] { model, tuning, simulation, conversion, report };

Check("fingerprints are canonical: order never matters, any change does", () =>
    Fingerprint.Of(("a", "1"), ("b", "2")) == Fingerprint.Of(("b", "2"), ("a", "1")) &&
    Fingerprint.Of(("a", "1"), ("b", "2")) != Fingerprint.Of(("a", "1"), ("b", "3")) &&
    Fingerprint.Of(("a", "1")) != Fingerprint.Of(("a", "1"), ("b", "")) &&
    Fingerprint.Of(("a", "1")).Length == 64);

Check("nothing changed: every validated result is Valid, validated for the domain, and may be exported", () =>
{
    var all = DependencyEngine.Evaluate(Initial(), Chain(Initial()).ToArray());
    return all.Count == 5 && all.Values.All(s => s.Status == ResultStatus.ValidatedForDomain && s.Validity == ValidityClass.Valid && s.ProofProblem == ProofProblem.None &&
                                                 s.OperationalExportAllowed && s.Reasons.Count == 0 && s.Action is null);
});

Check("replacing the active dataset makes EVERYTHING derived from it obsolete (cascade)", () => ObsoleteAfter(ConfigurationFacet.Dataset, "data-2").SetEquals(everything));

Check("a NEW import that the study does not use changes nothing: the dataset SELECTION is unchanged, so no result is obsolete and no history entry is added", () =>
{
    var original = Initial();
    var all = DependencyEngine.Evaluate(original, Chain(original).ToArray());
    var again = original.Apply(ConfigurationFacet.Dataset, "data-1", t0.AddHours(3), "carol", "import of another file, not selected");
    return ReferenceEquals(original, again) && all.Values.All(s => s.Validity == ValidityClass.Valid);
});

Check("changing the units, the signal mapping or the preprocessing (PROJECT facets) invalidates the model and its descendants", () =>
    new[] { (ConfigurationFacet.UnitsAndConversions, "units-2"), (ConfigurationFacet.SignalMapping, "map-2"), (ConfigurationFacet.Preprocessing, "pre-2") }
        .All(c => ObsoleteAfter(c.Item1, c.Item2).SetEquals(everything)));

Check("a change of algorithm or criteria version that affects results invalidates what was computed with the old one (and what derives from it)", () =>
    ObsoleteAfter(ConfigurationFacet.AlgorithmVersions, "algos-2").SetEquals(everything));

Check("changing the control strategy invalidates the tuning and its descendants but NOT the model (independent step)", () =>
{
    var obsolete = ObsoleteAfter(ConfigurationFacet.ControlStrategy, "pid-strategy");
    return obsolete.SetEquals(new[] { tuning, simulation, conversion, report }) && !obsolete.Contains(model);
});

Check("changing the manufacturer block invalidates only the conversion (and the report): the tuning and the simulation stay valid", () =>
    ObsoleteAfter(ConfigurationFacet.ManufacturerBlock, "pi_b-1").SetEquals(new[] { conversion, report }));

Check("changing the operating limits invalidates the tuning and the simulation (and what derives from them), not the model", () =>
{
    var obsolete = ObsoleteAfter(ConfigurationFacet.OperatingLimits, "lim-2");
    return obsolete.SetEquals(new[] { tuning, simulation, conversion, report }) && !obsolete.Contains(model);
});

Check("the reason says WHICH facet changed, from what to what, when and by whom, and the action to redo", () =>
{
    var original = Initial();
    var changed = original.Apply(ConfigurationFacet.UnitsAndConversions, "units-2", t0.AddHours(2), "bob", "unité corrigée");
    var all = DependencyEngine.Evaluate(changed, Chain(original).ToArray());
    var m = all[model];
    var reason = m.Reasons.Single();
    var downstream = all[tuning].Reasons.Single();
    return m.Status == ResultStatus.Obsolete && m.Validity == ValidityClass.Obsolete && reason is { Cause: ObsolescenceCause.FacetChanged, Facet: ConfigurationFacet.UnitsAndConversions,
               PreviousFingerprint: "units-1", CurrentFingerprint: "units-2", ChangedBy: "bob" } && reason.ChangedAt == t0.AddHours(2) && m.Action == "recompute_identification" &&
           downstream is { Cause: ObsolescenceCause.UpstreamObsolete } && downstream.Upstream == model && all[tuning].Action == "recompute_tuning";
});

Check("an obsolete result may NOT be exported or finally validated, nor anything built on it", () =>
{
    var original = Initial();
    var changed = original.Apply(ConfigurationFacet.UnitsAndConversions, "units-2", t0.AddHours(1), "bob");
    return DependencyEngine.Evaluate(changed, Chain(original).ToArray()).Values.All(s => !s.OperationalExportAllowed);
});

Check("independent results stay exportable when another branch is obsolete", () =>
{
    var original = Initial();
    var changed = original.Apply(ConfigurationFacet.ManufacturerBlock, "pi_b-1", t0.AddHours(1), "bob");
    var all = DependencyEngine.Evaluate(changed, Chain(original).ToArray());
    return all[model].OperationalExportAllowed && all[tuning].OperationalExportAllowed && all[simulation].OperationalExportAllowed &&
           !all[conversion].OperationalExportAllowed && !all[report].OperationalExportAllowed;
});

Check("history is kept: the old result is not modified, a recalculation is a NEW result, reverting restores currency", () =>
{
    var original = Initial();
    var oldNodes = Chain(original);
    var changed = original.Apply(ConfigurationFacet.UnitsAndConversions, "units-2", t0.AddHours(1), "bob");
    var newModel = Guid.Parse("00000000-0000-0000-0000-0000000000a1");
    var recomputed = oldNodes.Append(Node(newModel, ResultKind.Model, changed, Array.Empty<Guid>())).ToArray();
    var all = DependencyEngine.Evaluate(changed, recomputed);
    var reverted = changed.Apply(ConfigurationFacet.UnitsAndConversions, "units-1", t0.AddHours(3), "bob", "retour");
    var afterRevert = DependencyEngine.Evaluate(reverted, recomputed);
    return all[model].Status == ResultStatus.Obsolete && all[newModel].Validity == ValidityClass.Valid && all.Count == recomputed.Length &&
           changed.History.Count == original.History.Count + 1 && reverted.History.Count == changed.History.Count + 1 &&
           afterRevert[model].Validity == ValidityClass.Valid && afterRevert[newModel].Validity == ValidityClass.Obsolete;
});

Check("re-applying an identical value changes nothing and adds no history", () =>
{
    var original = Initial();
    var again = original.Apply(ConfigurationFacet.Dataset, "data-1", t0.AddHours(5), "carol");
    return ReferenceEquals(original, again) && again.History.Count == original.History.Count;
});

Check("the four classes are told apart: valid, not validated, refused, obsolete", () =>
{
    var cfg = Initial();
    var valid = Node(model, ResultKind.Model, cfg, Array.Empty<Guid>());
    var notValidated = Node(tuning, ResultKind.Tuning, cfg, Array.Empty<Guid>(), withProof: false);
    var refusedNode = Node(simulation, ResultKind.Simulation, cfg, Array.Empty<Guid>(), accepted: false);
    var obsolete = Node(conversion, ResultKind.BlockConversion, cfg, Array.Empty<Guid>());
    var changed = cfg.Apply(ConfigurationFacet.ManufacturerBlock, "other", t0.AddHours(1), "bob");
    var all = DependencyEngine.Evaluate(changed, new[] { valid, notValidated, refusedNode, obsolete });
    return all[model].Validity == ValidityClass.Valid && all[tuning].Validity == ValidityClass.NotValidated && all[simulation].Validity == ValidityClass.Refused &&
           all[conversion].Validity == ValidityClass.Obsolete && all[tuning].ProofProblem == ProofProblem.Missing;
});

Check("a refused or unproven result may never be exported", () =>
{
    var cfg = Initial();
    var refusedNode = Node(model, ResultKind.Model, cfg, Array.Empty<Guid>(), accepted: false);
    var unproven = Node(tuning, ResultKind.Tuning, cfg, Array.Empty<Guid>(), withProof: false);
    var all = DependencyEngine.Evaluate(cfg, new[] { refusedNode, unproven });
    return !all[model].OperationalExportAllowed && !all[tuning].OperationalExportAllowed;
});

Check("the proof is bound to the exact revision: a changed revision, data or assumptions make it DoesNotMatchRevision, not a free pass", () =>
{
    var cfg = Initial();
    var good = Node(model, ResultKind.Model, cfg, Array.Empty<Guid>());
    var revised = good with { RevisionFingerprint = "rev-changed" };
    var otherData = good with { DataFingerprint = "other-data" };
    var otherAssumptions = good with { AssumptionsFingerprint = "other-assumptions" };
    var all = new[] { revised, otherData, otherAssumptions }.Select((n, i) => n with { Id = Guid.Parse($"00000000-0000-0000-0000-0000000001{i:00}"), Proof = good.Proof }).ToArray();
    // a proof for another RESULT is refused too
    var moved = good with { Id = Guid.Parse("00000000-0000-0000-0000-000000000199") };
    var statuses = DependencyEngine.Evaluate(cfg, all.Append(moved).ToArray());
    return statuses.Values.All(s => s.ProofProblem == ProofProblem.DoesNotMatchRevision && s.Validity == ValidityClass.NotValidated && !s.OperationalExportAllowed);
});

Check("a forged or altered proof is not authentic (the seal detects it)", () =>
{
    var cfg = Initial();
    var good = Node(model, ResultKind.Model, cfg, Array.Empty<Guid>());
    var flipped = good with { Proof = good.Proof! with { Accepted = !good.Proof!.Accepted } };
    var edited = good with { Proof = good.Proof! with { CriteriaVersion = "criteria-9.9" } };
    var s = DependencyEngine.Evaluate(cfg, new[] { flipped });
    var e = DependencyEngine.Evaluate(cfg, new[] { edited });
    return s[model].ProofProblem == ProofProblem.NotAuthentic && !s[model].OperationalExportAllowed && e[model].ProofProblem == ProofProblem.NotAuthentic && good.Proof!.IsAuthentic;
});

Check("a legacy result (no dependency record, no proof object) is 'to verify', never obsolete; its stored decision still governs export, and it is flagged", () =>
{
    var cfg = Initial().Apply(ConfigurationFacet.Dataset, "data-9", t0.AddHours(1), "bob");
    var accepted = new ResultNode(model, ResultKind.Model, t0, null, Array.Empty<Guid>(), "r", "d", "a", LegacyAccepted: true);
    var refusedLegacy = new ResultNode(tuning, ResultKind.Tuning, t0, null, Array.Empty<Guid>(), "r", "d", "a", LegacyAccepted: false);
    var s = DependencyEngine.Evaluate(cfg, new[] { accepted, refusedLegacy });
    return s[model] is { Status: ResultStatus.ToVerify, LegacyWithoutDependencyRecord: true, OperationalExportAllowed: true } && s[model].Reasons.Count == 0 &&
           !s[tuning].OperationalExportAllowed;
});

Check("a result that did not pass its own gate is never exportable, whatever the configuration", () =>
{
    var all = DependencyEngine.Evaluate(Initial(), Chain(Initial(), accepted: false).ToArray());
    return all.Values.All(s => s.Validity == ValidityClass.Refused && !s.OperationalExportAllowed);
});

Check("a blocked result is Blocked and not exportable", () =>
{
    var blocked = Node(model, ResultKind.Model, Initial(), Array.Empty<Guid>()) with { Blocked = true };
    var status = DependencyEngine.Evaluate(Initial(), new[] { blocked })[model];
    return status.Status == ResultStatus.Blocked && !status.OperationalExportAllowed;
});

Check("a missing upstream result makes the result obsolete (validity cannot be proven)", () =>
{
    var orphan = Node(tuning, ResultKind.Tuning, Initial(), new[] { model });
    var status = DependencyEngine.Evaluate(Initial(), new[] { orphan })[tuning];
    return status.Status == ResultStatus.Obsolete && status.Reasons.Single().Cause == ObsolescenceCause.UpstreamMissing && !status.OperationalExportAllowed;
});

Check("the outcome never depends on the order of the results (deterministic)", () =>
{
    var original = Initial();
    var changed = original.Apply(ConfigurationFacet.ControlStrategy, "x", t0.AddHours(1), "bob");
    var nodes = Chain(original);
    var a = DependencyEngine.Evaluate(changed, nodes.ToArray());
    var b = DependencyEngine.Evaluate(changed, nodes.Reverse().ToArray());
    return a.Keys.All(k => a[k].Status == b[k].Status && a[k].Validity == b[k].Validity && a[k].Reasons.Count == b[k].Reasons.Count && a[k].OperationalExportAllowed == b[k].OperationalExportAllowed);
});

Check("a dependency cycle is an error, not an endless loop", () =>
{
    var a = Guid.Parse("00000000-0000-0000-0000-0000000000b1");
    var b = Guid.Parse("00000000-0000-0000-0000-0000000000b2");
    try
    {
        DependencyEngine.Evaluate(Initial(), new[] { Node(a, ResultKind.Tuning, Initial(), new[] { b }), Node(b, ResultKind.Tuning, Initial(), new[] { a }) });
        return false;
    }
    catch (InvalidDataException) { return true; }
});

Check("two results with the same identifier are refused", () =>
{
    var one = Node(model, ResultKind.Model, Initial(), Array.Empty<Guid>());
    try { DependencyEngine.Evaluate(Initial(), new[] { one, one }); return false; }
    catch (InvalidDataException) { return true; }
});

Check("a facet the rule table does not list for a kind never invalidates it (the report depends on upstream results only)", () =>
{
    var original = Initial();
    var lone = Node(report, ResultKind.Report, original, Array.Empty<Guid>()) with
    {
        FacetSnapshot = Snapshot(original, ResultKind.Report).Concat(new[] { KeyValuePair.Create(ConfigurationFacet.Dataset, "data-1") }).ToDictionary(p => p.Key, p => p.Value)
    };
    var changed = original.Apply(ConfigurationFacet.Dataset, "data-2", t0.AddHours(1), "bob");
    return DependencyEngine.Evaluate(changed, new[] { lone })[report].Status == ResultStatus.ValidatedForDomain;
});

Check("the rule table has a version, covers every kind and every facet is used by at least one kind", () =>
    DependencyEngine.RulesVersion == "1.2.0" && Enum.GetValues<ResultKind>().All(kind => DependencyRules.FacetsOf(kind) is not null) &&
    Enum.GetValues<ConfigurationFacet>().All(f => DependencyRules.ScopeOf(f) == FacetScope.Project
        ? Enum.GetValues<ResultKind>().Any(k => DependencyRules.FacetsOf(k).Contains(f)) && !Enum.GetValues<ResultKind>().Any(k => DependencyRules.OwnFacetsOf(k).Contains(f))
        : Enum.GetValues<ResultKind>().Any(k => DependencyRules.OwnFacetsOf(k).Contains(f)) && !Enum.GetValues<ResultKind>().Any(k => DependencyRules.FacetsOf(k).Contains(f))));

// ---- Dépendances enregistrées avec le résultat (tranche 2) ----
Check("dependencies: a result records ONLY the facets its kind depends on, survives a JSON round trip, and is invalidated exactly like the in-memory node", () =>
{
    var original = Initial();
    var captured = ResultDependencies.Capture(ResultKind.Model, original, Array.Empty<Guid>(), "rev", "data", "hyp");
    var json = System.Text.Json.JsonSerializer.Serialize(captured);
    var back = System.Text.Json.JsonSerializer.Deserialize<ResultDependencies>(json)!;
    if (back.Facets.Keys.Contains(nameof(ConfigurationFacet.PidParameters)) || back.Facets.Keys.Contains(nameof(ConfigurationFacet.IdentificationWindow)) || !back.Facets.ContainsKey(nameof(ConfigurationFacet.UnitsAndConversions))) return false;
    var node = back.ToNode(model, ResultKind.Model, t0);
    var same = DependencyEngine.Evaluate(original, new[] { node })[model];
    var changed = DependencyEngine.Evaluate(original.Apply(ConfigurationFacet.UnitsAndConversions, "units-9", t0.AddHours(1), "bob"), new[] { node })[model];
    var unrelated = DependencyEngine.Evaluate(original.Apply(ConfigurationFacet.ControlStrategy, "strategy-9", t0.AddHours(1), "bob"), new[] { node })[model];
    return same.Status != ResultStatus.Obsolete && changed.Status == ResultStatus.Obsolete && unrelated.Status != ResultStatus.Obsolete;
});

// ---- Parcours : un modèle accepté mais obsolète n'ouvre aucune étape aval et dit quoi faire ----
Check("journey: an accepted model that is obsolete blocks the downstream steps with the obsolescence message; a valid one opens them", () =>
{
    var valid = StudyJourney.Evaluate(new ProjectFacts(true, 2, 1, 1, 0));
    var obsolete = StudyJourney.Evaluate(new ProjectFacts(true, 2, 1, 1, 1));
    var mixed = StudyJourney.Evaluate(new ProjectFacts(true, 2, 2, 2, 1));
    return valid[7].State == StepState.Ready && obsolete[4].State == StepState.Ready && obsolete[5].State == StepState.Blocked && obsolete[7].State == StepState.Blocked &&
           obsolete[7].Detail == Loc.T("core.modele_obsolete_recalculez") && mixed[7].State == StepState.Ready && obsolete[7].Detail != Loc.T("core.aucun_modele_accepte_a_la");
});

Check("journey: facts without obsolescence information behave exactly as before (legacy projects)", () =>
    StudyJourney.Evaluate(new ProjectFacts(true, 1, 1, 1)).Select(step => step.State).SequenceEqual(StudyJourney.Evaluate(new ProjectFacts(true, 1, 1, 1, 0)).Select(step => step.State)));

// ---- Diagnostic automatique : lecture en constats avec raison ET action, sans seuil saisi ----
SignalDiagnosis Diag(double fraction = 0, int intervals = 0, int dropouts = 0, int duplicates = 0, bool coarse = false) =>
    new("1.1.0", true, fraction, Enumerable.Range(0, intervals).Select(i => new SaturationInterval("max", 100, 10 * i, 10 * i + 5)).ToArray(), Enumerable.Range(0, dropouts).ToArray(), duplicates, 599, coarse, 600, 600, 0);

Check("diagnosis: a clean signal gives no finding (never a 'fit for use' verdict)", () => DiagnosisFindings.Evaluate(Diag(), "PV").Count == 0 && DiagnosisFindings.Evaluate(Diag(), "MV").Count == 0);

Check("diagnosis: every finding carries a code, an explanation AND an action", () =>
{
    var all = DiagnosisFindings.Evaluate(Diag(0.4, 3, 7, 500, true), "PV");
    return all.Select(f => f.Code).SequenceEqual(new[] { "saturation", "sensor_dropout_possible", "clock_coarser_than_sampling" }) &&
           all.All(f => !string.IsNullOrWhiteSpace(f.Explanation) && !string.IsNullOrWhiteSpace(f.Action) && f.Explanation != f.Action);
});

Check("diagnosis: a command is described as saturation of the command, a measurement as a possible stuck or saturated sensor, and a command never reports a sensor dropout", () =>
{
    var command = DiagnosisFindings.Evaluate(Diag(0.4, 3, 7), "MV");
    var measure = DiagnosisFindings.Evaluate(Diag(0.4, 3, 7), "PV");
    return command.Count == 1 && command[0].Code == "saturation" && measure.Count == 2 && command[0].Explanation != measure[0].Explanation;
});

Check("diagnosis: the share and the interval count appear in the explanation (nothing hidden)", () =>
    DiagnosisFindings.Evaluate(Diag(0.388, 12), "MV")[0].Explanation.Contains("12") && DiagnosisFindings.Evaluate(Diag(0.388, 12), "MV")[0].Explanation.Contains("38"));

// ---- Format de temps « secondes écoulées » (F-CL-1) ----
Check("csv format: an elapsed-seconds time is a non-default format, serialised with the UTC zone, and described for the user", () =>
{
    var format = new CsvFormat(".", new CsvTimeFormat(CsvFormat.ElapsedSeconds, "UTC"));
    var json = System.Text.Json.JsonSerializer.Serialize(format);
    return !format.IsDefault && format.Describe().Contains("écoulé") && json.Contains("elapsed_seconds") && json.Contains("UTC");
});

Check("diagnosis (algorithm 1.2.0): an initial stay at a limit is never presumed normal — reported as undetermined with explanation and action, confirmed stays keep their own share, data is never removed", () =>
{
    var shares = new Dictionary<string, double> { [SaturationStatus.Confirmed] = 0.2, [SaturationStatus.NormalInitial] = 0.0, [SaturationStatus.Indeterminate] = 0.1 };
    var mixed = new SignalDiagnosis("1.2.0", true, 0.3, new[] { new SaturationInterval("min", 0, 0, 59, SaturationStatus.Indeterminate), new SaturationInterval("max", 100, 300, 420, SaturationStatus.Confirmed) },
        Array.Empty<int>(), 0, 599, false, 600, 600, 0, shares);
    var found = DiagnosisFindings.Evaluate(mixed, "MV");
    var onlyInitial = DiagnosisFindings.Evaluate(new SignalDiagnosis("1.2.0", true, 0.1, new[] { new SaturationInterval("min", 0, 0, 59, SaturationStatus.Indeterminate) },
        Array.Empty<int>(), 0, 599, false, 600, 600, 0, new Dictionary<string, double> { [SaturationStatus.Confirmed] = 0, [SaturationStatus.NormalInitial] = 0, [SaturationStatus.Indeterminate] = 0.1 }), "MV");
    var declaredNormal = DiagnosisFindings.Evaluate(new SignalDiagnosis("1.2.0", true, 0.1, new[] { new SaturationInterval("min", 0, 0, 59, SaturationStatus.NormalInitial) },
        Array.Empty<int>(), 0, 599, false, 600, 600, 0, new Dictionary<string, double> { [SaturationStatus.Confirmed] = 0, [SaturationStatus.NormalInitial] = 0.1, [SaturationStatus.Indeterminate] = 0 }), "MV");
    return found.Select(f => f.Code).SequenceEqual(new[] { "saturation", "saturation_indeterminate" }) && found.All(f => f.Explanation.Length > 0 && f.Action.Length > 0) &&
           found[0].Explanation.Contains("20") && found[1].Explanation.Contains("10") && onlyInitial.Select(f => f.Code).SequenceEqual(new[] { "saturation_indeterminate" }) && declaredNormal.Count == 0;
});

Check("dependencies: a new result built on a LEGACY upstream (no recorded dependencies) tracks only what can be tracked, and is therefore neither obsolete nor blocked", () =>
{
    var cfg = Initial();
    var legacyModel = Guid.Parse("00000000-0000-0000-0000-0000000000d1"); var legacyTuning = Guid.Parse("00000000-0000-0000-0000-0000000000d2"); var newSimulation = Guid.Parse("00000000-0000-0000-0000-0000000000d3");
    var tracked = ResultDependencies.Tracked((legacyModel, null), (legacyTuning, null));
    var deps = ResultDependencies.Capture(ResultKind.Simulation, cfg, tracked, "rev", "data", "assumptions");
    var status = DependencyEngine.Evaluate(cfg, new[] { deps.ToNode(newSimulation, ResultKind.Simulation, t0) })[newSimulation];
    // and a legacy upstream that DID record its dependencies is tracked, so removing it from the evaluation is still detected
    var modern = ResultDependencies.Tracked((legacyModel, deps), (legacyTuning, null));
    var withModern = ResultDependencies.Capture(ResultKind.Simulation, cfg, modern, "rev", "data", "assumptions");
    var orphan = DependencyEngine.Evaluate(cfg, new[] { withModern.ToNode(newSimulation, ResultKind.Simulation, t0) })[newSimulation];
    return tracked.Count == 0 && status.Status != ResultStatus.Obsolete && modern.SequenceEqual(new[] { legacyModel }) && orphan.Status == ResultStatus.Obsolete;
});

Check("refusal explanation: a baseline refusal says what was measured, whether ordinary noise explains it, and what to do; nothing here is a threshold", () =>
{
    var noisy = new[] { new TrialRefusalFacts("training", 20, 0.5, 1.8, 0.05, 9.0), new TrialRefusalFacts("validation", 20, 0.5, 1.2, 0.4, 9.0) };
    var drifting = new[] { new TrialRefusalFacts("validation", 20, 0.1, 1.9, 0.0004, 9.0) };
    var a = RefusalExplanation.Describe("fit_baseline", noisy, 1.5);
    var b = RefusalExplanation.Describe("fit_baseline", drifting, 1.5);
    return a is not null && b is not null && a.Contains("1,8") | a.Contains("1.8") && a.Contains("5") && a.Contains("20") && b.Contains("stabilisation") && !a.Contains("stabilisation") && a != b;
});

Check("refusal explanation: a response refusal states the engine rule (4 x tolerance) and the amplitude factor of the complementary trial", () =>
{
    var facts = new[] { new TrialRefusalFacts("training", 20, 0.1, 0.2, 0.5, 9.0), new TrialRefusalFacts("validation", 20, 0.1, 0.2, 0.5, 2.0) };
    var text = RefusalExplanation.Describe("fit_response", facts, 1.0);          // weakest response 2.0, required 4 x 1.0 = 4.0 -> factor 2.0
    var zero = RefusalExplanation.Describe("fit_response", new[] { new TrialRefusalFacts("training", 20, 0.1, 0.2, 0.5, 0.0) }, 1.0);
    return text is not null && text.Contains("validation") && text.Contains("4 fois") && (text.Contains("2,0") || text.Contains("2.0")) && zero is not null && zero.Contains("ne varie pas");
});

Check("refusal explanation: other codes, no facts or an invalid tolerance give nothing (the original refusal stays alone)", () =>
    RefusalExplanation.Describe("fit_step", new[] { new TrialRefusalFacts("training", 20, 0.1, 0.2, 0.5, 9.0) }, 1.0) is null &&
    RefusalExplanation.Describe("fit_baseline", Array.Empty<TrialRefusalFacts>(), 1.0) is null &&
    RefusalExplanation.Describe("fit_baseline", new[] { new TrialRefusalFacts("training", 20, 0.1, 0.2, 0.5, 9.0) }, double.NaN) is null);

Check("project advice: one plain conclusion from the stored facts; obsolete first, accepted model next, refused studies look for a way out, data stages say what to do", () =>
{
    var none = ProjectAdvice.Conclude(new ProjectFacts(false, 0, 0, 0));
    var imported = ProjectAdvice.Conclude(new ProjectFacts(true, 2, 0, 0));
    var refused = ProjectAdvice.Conclude(new ProjectFacts(true, 2, 3, 0));
    var accepted = ProjectAdvice.Conclude(new ProjectFacts(true, 2, 3, 1));
    var obsolete = ProjectAdvice.Conclude(new ProjectFacts(true, 2, 3, 1, ObsoleteModels: 1));
    return none is { Explanation: "start", Action: "import_or_acquire_data" } && imported is { Explanation: "data_imported", Action: "diagnose_then_identify" } &&
           refused is { Conclusion: AdvisorConclusion.ModelNotRepresentative, Action: "try_alternative_model" } && accepted is { Conclusion: AdvisorConclusion.ModelUsable, Action: "compute_tuning" } &&
           obsolete is { Conclusion: AdvisorConclusion.ResultObsoleteRecompute, Action: "recompute_identification" };
});

Check("project advice: every explanation and action code has a text, and the phrase carries conclusion, cause and action (nothing empty, no code leaks)", () =>
    ProjectAdvice.ExplanationCodes.All(c => !Loc.T("core.advisor_pourquoi_" + c).StartsWith("core.", StringComparison.Ordinal) && Loc.T("core.advisor_pourquoi_" + c).Length > 10) &&
    ProjectAdvice.ActionCodes.All(c => !Loc.T("core.advisor_action_" + c).StartsWith("core.", StringComparison.Ordinal) && Loc.T("core.advisor_action_" + c).Length > 10) &&
    Enum.GetValues<AdvisorConclusion>().All(c => !Loc.T("core.advisor_titre_" + c).StartsWith("core.", StringComparison.Ordinal)) &&
    ProjectAdvice.Describe(ProjectAdvice.Conclude(new ProjectFacts(true, 2, 3, 1))).Contains("modèle utilisable") &&
    DependencyRules.ActionFor(ResultKind.Model) is { } a && ProjectAdvice.ActionCodes.Contains(a));

Check("orientation: every code has a plain text in both dimensions and the four lines are present (nothing empty, no code leaks)", () =>
{
    var leaks = 0;
    foreach (var mode in OrientationText.Modes) foreach (var proof in OrientationText.Proofs) foreach (var evidence in OrientationText.Evidences)
        foreach (var category in OrientationText.Categories) foreach (var reason in OrientationText.Reasons)
        {
            var text = OrientationText.Describe(new TrialOrientation(new AcquisitionOrientation(mode, evidence, proof), new DynamicsOrientation(category, reason), new AdequacyOrientation(false, 120, 12.5, 0.6),
                new FamilyOrientation(new[] { "FOPDT" }, null, OrientationText.AdviceCodes, "x")));
            if (text.Contains("core.orient") || text.Split('\n').Length < 4) leaks++;
        }
    return leaks == 0;
});

Check("orientation: acquisition mode and dynamics are two separate lines; an undetermined trial imposes no family and asks for a complementary trial", () =>
{
    var undetermined = new TrialOrientation(new AcquisitionOrientation("open_loop", "clean_command_step", "probable"), new DynamicsOrientation("undetermined", "noise_too_high_to_settle"),
        new AdequacyOrientation(true, 300, 8.0, 0.1), new FamilyOrientation(Array.Empty<string>(), null, new[] { "reduce_measurement_noise", "apply_a_larger_step" }, "noise_too_high_to_settle"));
    var text = OrientationText.Describe(undetermined);
    var lines = text.Split('\n');
    return lines[0].Contains("boucle ouverte") && lines[1].Contains("indéterminée") && text.Contains("Aucune famille de modèle n'est imposée") && text.Contains("bruit") && text.Contains("échelon plus ample");
});

Check("orientation: an undetermined open-loop trial may EXAMINE several families (aid, not a condition) without declaring the dynamics or imposing one", () =>
{
    var examined = new TrialOrientation(new AcquisitionOrientation("open_loop", "clean_command_step", "probable"), new DynamicsOrientation("undetermined", "noise_too_high_to_settle"),
        new AdequacyOrientation(true, 300, 8.0, 0.1), new FamilyOrientation(new[] { "Integrateur", "FOPDT", "IntegrateurInertie", "SOPDT" }, null,
            new[] { "compare_automatically_on_independent_validation", "extend_the_trial" }, "noise_too_high_to_settle", true));
    var text = OrientationText.Describe(examined);
    var lines = text.Split('\n');
    return lines[1].Contains("indéterminée") && text.Contains("aucune famille n'est imposée") && text.Contains("Intégrateur avec inertie") && !text.Contains("IntegrateurInertie") && !text.Contains("core.");
});

Check("family comparison: the three states of the conclusion are said in plain words, never merged, and no code leaks", () =>
{
    ComparisonCriteria criteria = new(0.2, 0.5);
    FamilyCandidate Candidate(string name, double? rmse, string state, params string[] reasons) => new(name, rmse, rmse is null ? null : 0.1, reasons, state, reasons);
    string Reason(string code) => code;
    var supported = new FamilyComparison("1.1.0", "supported", "IntegrateurInertie", "significantly_better_higher_order",
        new[] { Candidate("Integrateur", 0.05, "adequate"), Candidate("IntegrateurInertie", 0.01, "adequate") }, criteria, new HoldoutTest(9.5, 2.1, 0.99));
    var insufficient = new FamilyComparison("1.1.0", "insufficient_data", null, "insufficient_evidence",
        new[] { Candidate("FOPDT", 0.5, "incompatible", "validation_rmse"), Candidate("SOPDT", null, "insufficient_data", "not_applicable:fit_integrator_tail") }, criteria, null);
    var incompatible = new FamilyComparison("1.1.0", "all_incompatible", null, "insufficient_evidence",
        new[] { Candidate("FOPDT", 0.5, "incompatible", "validation_rmse"), Candidate("SOPDT", 0.4, "incompatible", "validation_residuals") }, criteria, null);
    var a = string.Join("\n", FamilyComparisonText.Describe(supported, "bar", Reason));
    var b = string.Join("\n", FamilyComparisonText.Describe(insufficient, "bar", Reason));
    var c = string.Join("\n", FamilyComparisonText.Describe(incompatible, "bar", Reason));
    return a.Contains("Famille proposée : Intégrateur avec inertie") && a.Contains("significative") && b.Contains("Données insuffisantes") && b.Contains("Ce n'est pas la preuve") &&
           b.Contains("non applicable") && c.Contains("Aucune famille examinée n'est compatible") && !(a + b + c).Contains("core.") && !(a + b + c).Contains("IntegrateurInertie") &&
           b.Contains("incompatibilité démontrée") && !a.Contains("Données insuffisantes") && !c.Contains("Données insuffisantes");
});

Check("family comparison: fitness for control is shown apart from identification quality, with an automatically estimated variation, and says what to do when data are insufficient", () =>
{
    ComparisonCriteria criteria = new(0.2, 0.5);
    FamilyCandidate Candidate(string name, double? rmse, string state, params string[] reasons) => new(name, rmse, 0.1, reasons, state, reasons);
    var fit = new FamilyComparison("1.2.0", "all_incompatible", null, "insufficient_evidence", new[] { Candidate("FOPDT", 0.5, "incompatible", "validation_rmse") }, criteria, null,
        new Dictionary<string, FamilyFitness> { ["FOPDT"] = new("fit_for_control", 0.05, 0.12, null) }, "FOPDT", "supported");
    var poor = fit with { Fitness = new Dictionary<string, FamilyFitness> { ["FOPDT"] = new("insufficient_data", 0.05, null, "x") }, FitSelected = null, FitConclusion = "insufficient_data" };
    var a = string.Join("\n", FamilyComparisonText.Describe(fit, "bar", c => c));
    var b = string.Join("\n", FamilyComparisonText.Describe(poor, "bar", c => c));
    var withCause = poor with { Fitness = new Dictionary<string, FamilyFitness> { ["FOPDT"] = new("insufficient_data", 0.05, null, "blocking_estimation_warning:parameter_bound,short_horizon") } };
    var d = string.Join("\n", FamilyComparisonText.Describe(withCause, "bar", c => c));
    if (!(d.Contains("Action recommandée") && d.Contains("plus ample") && d.Contains("stabilisation") && !d.Contains("core."))) return false;
    return a.Contains("Aptitude à la régulation") && a.Contains("12") && a.Contains("deux notions distinctes") && !a.Contains("saisi") && b.Contains("données insuffisantes") && b.Contains("essais indépendants") && !(a + b).Contains("core.");
});

Check("fitness for control: a gate-refused study fit for control may be tuned with the ESTIMATED variation, never lowered by an expert's value; no fitness, no tuning", () =>
{
    var criteria = new ComparisonCriteria(0.2, 0.5);
    var fit = new FitnessAssessment("1.2.0", "fit_for_control", 0.12, 0.08);
    var refused = new ValidationAssessment("1.0", false, new[] { "validation_rmse" }, criteria);
    var fitted = refused with { Fitness = fit };
    var unfit = refused with { Fitness = new FitnessAssessment("1.2.0", "unfit", 0.6, 0.6) };
    var tooWide = refused with { Fitness = new FitnessAssessment("1.2.0", "fit_for_control", 0.7, 0.6) };
    return fit.IsFitForControl && Math.Abs(fit.EffectiveVariationPercent(null) - 12) < 1e-9 && Math.Abs(fit.EffectiveVariationPercent(5) - 12) < 1e-9 && Math.Abs(fit.EffectiveVariationPercent(20) - 20) < 1e-9 &&
           !unfit.Fitness!.IsFitForControl && !tooWide.Fitness!.IsFitForControl && fitted.Fitness!.IsFitForControl && !refused.Accepted &&
           new FitnessAssessment("1.2.0", "compatible", 0.16, 0.05).AppliesVariation && !new FitnessAssessment("1.2.0", "unfit", 0.3, 0.3).AppliesVariation &&
           !new FitnessAssessment("1.2.0", "compatible", 0.7, 0.3).AppliesVariation && Math.Abs(new FitnessAssessment("1.2.0", "compatible", 0.16, 0.05).EffectiveVariationPercent(null) - 16) < 1e-9;
});

Check("fitness for control: an estimation failure or a gain sign change is explicit, never an applied variation nor a robust tuning", () =>
{
    var failed = new FitnessAssessment("-", "estimation_failed", 0, null, "no_swapped_fit");
    var flipped = new FitnessAssessment("1.2.0", "unfit", 0, 0.05, "gain_sign_inconsistent_between_trials");
    return failed.EstimationFailed && !failed.AppliesVariation && !failed.IsFitForControl && !flipped.AppliesVariation && !flipped.IsFitForControl && !flipped.EstimationFailed &&
           !new FitnessAssessment("1.2.0", "compatible", 0.1, 0.1).EstimationFailed &&
           new FamilyFitness("compatible", 0.05, null, null, "no_swapped_fit").EstimationFailure == "no_swapped_fit";
});

Check("guided tuning: robustness is established only with quantified uncertainty and no estimation failure", () =>
{
    var basis = new GuidedTuning("1", "recommended", "balanced", 1.7, "SOPDT", UncertaintyQuantified: true);
    return basis.IsRobustnessEstablished && !(basis with { UncertaintyQuantified = false }).IsRobustnessEstablished &&
           !(basis with { Warnings = ["variation_estimation_failed:no_swapped_fit"] }).IsRobustnessEstablished && !(basis with { Decision = "refused" }).IsRobustnessEstablished &&
           (basis with { Warnings = ["second_pole_uncertainty_not_propagated"] }).IsRobustnessEstablished &&
           !(basis with { Warnings = ["integrator_structure_not_assessed"] }).IsRobustnessEstablished &&         // F20: an integrator study without model set is never presented as robust
           (basis with { Warnings = ["robustness_judged_on_model_set"] }).IsRobustnessEstablished;
});

Check("integrator structure (F20) round-trips through the study JSON and older studies deserialize without it", () =>
{
    var options = new System.Text.Json.JsonSerializerOptions(System.Text.Json.JsonSerializerDefaults.Web);
    var json = """{"basis":"ipdt_profile_region_99","gain":0.002,"tauSeconds":40,"delaySeconds":10,"gainStandardError":0.00005,"tauIntervalSeconds":[5,180],"delayIntervalSeconds":[4,22]}""";
    var structure = System.Text.Json.JsonSerializer.Deserialize<IntegratorStructure>(json, options);
    var back = System.Text.Json.JsonSerializer.Serialize(structure, options);
    var again = System.Text.Json.JsonSerializer.Deserialize<IntegratorStructure>(back, options);
    var training = new FitDiagnostics(10, 1, 0, 0, 10, 0.1, 0.1, 0.9, 0.1, []);
    var result = new IdentificationResult("1.4.0", 0.002, null, 10, null, null, 20, [], training, training, Structure: structure);
    var restored = System.Text.Json.JsonSerializer.Deserialize<IdentificationResult>(System.Text.Json.JsonSerializer.Serialize(result, options), options);
    var legacy = System.Text.Json.JsonSerializer.Deserialize<IdentificationResult>(System.Text.Json.JsonSerializer.Serialize(result with { Structure = null }, options).Replace(",\"structure\":null", ""), options);
    return structure is { TauSeconds: 40, GainStandardError: 0.00005 } && again is { TauIntervalSeconds: [5, 180], DelayIntervalSeconds: [4, 22] } &&
           restored?.Structure is { Basis: "ipdt_profile_region_99" } && legacy is { Structure: null };
});

Check("orientation: the family hint contradicts only a wrong-looking choice, names the closed loop, and never selects", () =>
{
    TrialOrientation Make(string mode, string category) => new(new AcquisitionOrientation(mode, "clean_command_step", "probable"), new DynamicsOrientation(category, category == "integrating" ? "constant_slope" : "settled_tail"),
        null, new FamilyOrientation(Array.Empty<string>(), null, Array.Empty<string>(), "x"));
    var a = OrientationText.FamilyHint(Make("open_loop", "integrating"), ModelFamily.FOPDT);
    var b = OrientationText.FamilyHint(Make("open_loop", "self_regulating"), ModelFamily.Integrateur);
    var c = OrientationText.FamilyHint(Make("closed_loop", "undetermined"), ModelFamily.FOPDT);
    return a is not null && a.Contains("Intégrateur") && a.Contains("essai court") && b is not null && b.Contains("FOPDT") && c is not null && c.Contains("boucle fermée") &&
           OrientationText.FamilyHint(Make("open_loop", "integrating"), ModelFamily.Integrateur) is null && OrientationText.FamilyHint(Make("open_loop", "self_regulating"), ModelFamily.FOPDT) is null;
});

// ---- Option C (configuration active hybride, décision du client du 2026-11-28) ----
Check("option C: a facet that belongs to a STUDY (window, method, process or PID parameters) can never enter the project configuration, so it can never obsolete another study", () =>
    new[] { ConfigurationFacet.IdentificationWindow, ConfigurationFacet.IdentificationMethod, ConfigurationFacet.ProcessParameters, ConfigurationFacet.PidParameters }.All(facet =>
    {
        try { ProjectConfiguration.Empty.Apply(facet, "x", t0, "a"); return false; }
        catch (InvalidOperationException) { return DependencyRules.ScopeOf(facet) == FacetScope.Study; }
    }));

Check("option C: two studies with their OWN windows and methods coexist and stay valid; recomputing one creates a new result and never touches the other", () =>
{
    var cfg = Initial();
    var a = Guid.Parse("00000000-0000-0000-0000-0000000000b1"); var b = Guid.Parse("00000000-0000-0000-0000-0000000000b2");
    var studyA = Node(a, ResultKind.Model, cfg, Array.Empty<Guid>(), revision: Fingerprint.Of(("window", "rows 100-400"), ("method", "FOPDT")));
    var studyB = Node(b, ResultKind.Model, cfg, Array.Empty<Guid>(), revision: Fingerprint.Of(("window", "rows 100-900"), ("method", "SOPDT")));
    var all = DependencyEngine.Evaluate(cfg, new[] { studyA, studyB });
    return studyA.RevisionFingerprint != studyB.RevisionFingerprint && all[a].Validity == ValidityClass.Valid && all[b].Validity == ValidityClass.Valid && all[a].OperationalExportAllowed && all[b].OperationalExportAllowed;
});

Check("option C: a change of a COMMON dependency obsoletes exactly the results that depend on it, in every study, with reason and action; independent steps stay valid", () =>
{
    var cfg = Initial();
    var a = Guid.Parse("00000000-0000-0000-0000-0000000000b1"); var b = Guid.Parse("00000000-0000-0000-0000-0000000000b2");
    var tuningA = Guid.Parse("00000000-0000-0000-0000-0000000000c1"); var tuningB = Guid.Parse("00000000-0000-0000-0000-0000000000c2");
    var nodes = new[]
    {
        Node(a, ResultKind.Model, cfg, Array.Empty<Guid>(), revision: "rev-a"), Node(b, ResultKind.Model, cfg, Array.Empty<Guid>(), revision: "rev-b"),
        Node(tuningA, ResultKind.Tuning, cfg, new[] { a }), Node(tuningB, ResultKind.Tuning, cfg, new[] { b }),
    };
    var units = DependencyEngine.Evaluate(cfg.Apply(ConfigurationFacet.UnitsAndConversions, "units-2", t0.AddHours(1), "bob", "unité corrigée"), nodes);
    var limits = DependencyEngine.Evaluate(cfg.Apply(ConfigurationFacet.OperatingLimits, "lim-2", t0.AddHours(1), "bob"), nodes);
    return units.Values.All(s => s.Status == ResultStatus.Obsolete && !s.OperationalExportAllowed && s.Reasons.Count == 1 && s.Action is not null) &&           // units: both models and both tunings
           limits[a].Validity == ValidityClass.Valid && limits[b].Validity == ValidityClass.Valid &&                                                    // limits: the models are untouched...
           limits[tuningA].Status == ResultStatus.Obsolete && limits[tuningB].Status == ResultStatus.Obsolete && !limits[tuningA].OperationalExportAllowed; // ...the tunings are not
});

Check("option C: the history stays consultable: an obsolete result keeps its reason (facet, previous and current value, who, when) and the project configuration keeps every change", () =>
{
    var cfg = Initial();
    var changed = cfg.Apply(ConfigurationFacet.SignalMapping, "map-2", t0.AddHours(1), "bob", "colonne PV corrigée");
    var all = DependencyEngine.Evaluate(changed, Chain(cfg).ToArray());
    var reason = all[model].Reasons.Single();
    return changed.History.Last() is { Facet: ConfigurationFacet.SignalMapping, PreviousFingerprint: "map-1", Fingerprint: "map-2", Actor: "bob", Reason: "colonne PV corrigée" } &&
           reason is { Facet: ConfigurationFacet.SignalMapping, PreviousFingerprint: "map-1", CurrentFingerprint: "map-2", ChangedBy: "bob" } && all.Count == 5;
});

// ---- Advisor : one plain conclusion, why, and what to do (no threshold is ever asked from the user) ----
var none = new RecourseOptions(false, false, false);
var all3 = new RecourseOptions(true, true, true);
ConclusionInput In(DataSufficiency d, ModelVerdict m, TuningVerdict t, RecourseOptions? r = null, NodeStatus? status = null) => new(status, d, m, t, r ?? none);

Check("advisor: a good case gives 'tuning recommended' with the next action", () =>
    Advisor.Conclude(In(DataSufficiency.Sufficient, ModelVerdict.Accepted, TuningVerdict.Recommended)) is { Conclusion: AdvisorConclusion.TuningRecommended, Action: "simulate_then_validate" });

Check("advisor: an unstable tuning is NEVER recommended, whatever the model says, and the recourse order is alternative model, robust tuning, complementary trial, then no recommendation", () =>
    Advisor.Conclude(In(DataSufficiency.Sufficient, ModelVerdict.Accepted, TuningVerdict.NotRecommendedUnstable, all3)) is { Conclusion: AdvisorConclusion.TuningNotRecommended, Action: "try_alternative_model" } &&
    Advisor.Conclude(In(DataSufficiency.Sufficient, ModelVerdict.Accepted, TuningVerdict.NotRecommendedUnstable, new RecourseOptions(false, true, true))) is { Action: "use_more_robust_tuning" } &&
    Advisor.Conclude(In(DataSufficiency.Sufficient, ModelVerdict.Accepted, TuningVerdict.NotRecommendedUnstable, new RecourseOptions(false, false, true))) is { Conclusion: AdvisorConclusion.ComplementaryTestNeeded, Action: "run_complementary_trial" } &&
    Advisor.Conclude(In(DataSufficiency.Sufficient, ModelVerdict.Accepted, TuningVerdict.NotRecommendedUnstable, none)) is { Conclusion: AdvisorConclusion.TuningNotRecommended, Action: "no_recommendation_possible" });

Check("advisor: insufficient robustness behaves like instability (no recommendation, recourse first)", () =>
    Advisor.Conclude(In(DataSufficiency.Sufficient, ModelVerdict.Accepted, TuningVerdict.NotRecommendedInsufficientRobustness, new RecourseOptions(false, true, false))) is
        { Conclusion: AdvisorConclusion.TuningNotRecommended, Explanation: "robustness_insufficient", Action: "use_more_robust_tuning" });

Check("advisor: high uncertainty seeks a way out before a definitive refusal", () =>
    Advisor.Conclude(In(DataSufficiency.Sufficient, ModelVerdict.RefusedUncertain, TuningVerdict.NotComputed, new RecourseOptions(false, false, true))) is
        { Conclusion: AdvisorConclusion.ComplementaryTestNeeded, Action: "run_complementary_trial" });

Check("advisor: insufficient data asks for a complementary trial", () =>
    Advisor.Conclude(In(DataSufficiency.Insufficient, ModelVerdict.NotValidatedYet, TuningVerdict.NotComputed)) is { Conclusion: AdvisorConclusion.ComplementaryTestNeeded, Explanation: "data_insufficient" });

Check("advisor: a model not representative proposes an alternative model first", () =>
    Advisor.Conclude(In(DataSufficiency.Sufficient, ModelVerdict.RefusedNotRepresentative, TuningVerdict.NotComputed, all3)) is { Conclusion: AdvisorConclusion.ModelNotRepresentative, Action: "try_alternative_model" });

Check("advisor: an accepted model without tuning is 'model usable' and says to compute the tuning", () =>
    Advisor.Conclude(In(DataSufficiency.Sufficient, ModelVerdict.Accepted, TuningVerdict.NotComputed)) is { Conclusion: AdvisorConclusion.ModelUsable, Action: "compute_tuning" });

Check("advisor: an OBSOLETE result is shown as 'to recompute' with the facet that changed, even if its content looked good", () =>
{
    var original = Initial();
    var changed = original.Apply(ConfigurationFacet.UnitsAndConversions, "units-2", t0.AddHours(1), "bob");
    var status = DependencyEngine.Evaluate(changed, Chain(original).ToArray())[model];
    var r = Advisor.Conclude(In(DataSufficiency.Sufficient, ModelVerdict.Accepted, TuningVerdict.Recommended, all3, status));
    return r is { Conclusion: AdvisorConclusion.ResultObsoleteRecompute, Explanation: "obsolete_facet_changed", Action: "recompute_identification", Facet: ConfigurationFacet.UnitsAndConversions };
});

Check("advisor: every combination yields a conclusion WITH an explanation and an action (exhaustive)", () =>
{
    var count = 0;
    foreach (var d in Enum.GetValues<DataSufficiency>())
        foreach (var m in Enum.GetValues<ModelVerdict>())
            foreach (var t in Enum.GetValues<TuningVerdict>())
                foreach (var alt in new[] { false, true })
                    foreach (var rob in new[] { false, true })
                        foreach (var trial in new[] { false, true })
                        {
                            var r = Advisor.Conclude(In(d, m, t, new RecourseOptions(alt, rob, trial)));
                            if (string.IsNullOrWhiteSpace(r.Explanation) || string.IsNullOrWhiteSpace(r.Action)) return false;
                            // never recommend a tuning that is unstable or not robust, or whose model is not accepted
                            if (r.Conclusion == AdvisorConclusion.TuningRecommended && (t != TuningVerdict.Recommended || m != ModelVerdict.Accepted)) return false;
                            count++;
                        }
    return count == 3 * 4 * 5 * 8;
});

// ADR 0014, tranche 1: trial event journal (pure model).
{
    var proj = Guid.Parse("00000000-0000-0000-0000-0000000000f1");
    var sess = Guid.Parse("00000000-0000-0000-0000-0000000000f2");
    var at = new DateTimeOffset(2026, 12, 5, 10, 0, 0, TimeSpan.Zero);
    TrialEvent Ev(TrialEvent? prev, string kind, string detail = "{}") => TrialEventChain.Next(prev, proj, sess, kind, at, at.AddSeconds(1), detail);
    List<TrialEvent> Session(params string[] kinds)
    {
        var list = new List<TrialEvent>(); TrialEvent? prev = null;
        foreach (var k in kinds) { prev = Ev(prev, k); list.Add(prev); }
        return list;
    }
    bool Refused(Func<object> action) { try { action(); return false; } catch (Exception e) when (e is ArgumentException or InvalidOperationException) { return true; } }
    var normal = Session(TrialEventKinds.SessionStarted, TrialEventKinds.StepDetected, TrialEventKinds.SaturationEntered, TrialEventKinds.SaturationLeft,
        TrialEventKinds.ModeChanged, TrialEventKinds.CommunicationLost, TrialEventKinds.CommunicationRestored, TrialEventKinds.Interrupted,
        TrialEventKinds.Resumed, TrialEventKinds.SessionEnded);

    Check("journal d'essai : une session complète (10 types) est intègre, séquence 1..10", () =>
        TrialEventChain.Verify(normal) is { Intact: true, Events: 10 } && normal.Select(e => e.Sequence).SequenceEqual(Enumerable.Range(1, 10).Select(i => (long)i)));
    Check("journal d'essai : la vérification ne dépend pas de l'ordre de lecture", () => TrialEventChain.Verify(Enumerable.Reverse(normal)).Intact);
    Check("journal d'essai : modifier le détail d'un événement rompt la chaîne à cet événement", () =>
    {
        var forged = normal.ToList(); forged[3] = forged[3] with { Detail = "{\"x\":1}" };
        var v = TrialEventChain.Verify(forged);
        return !v.Intact && v.FirstBrokenSequence == 4;
    });
    Check("journal d'essai : supprimer un événement du milieu est détecté (séquence non contiguë)", () =>
    {
        var cut = normal.Where(e => e.Sequence != 5).ToList();
        var v = TrialEventChain.Verify(cut);
        return !v.Intact && v.FirstBrokenSequence == 6 && v.Problem == "séquence non contiguë";
    });
    Check("journal d'essai : modifier l'instant source ou le type est détecté", () =>
        !TrialEventChain.Verify(normal.Select((e, i) => i == 2 ? e with { SourceTime = e.SourceTime.AddSeconds(1) } : e)).Intact
        && !TrialEventChain.Verify(normal.Select((e, i) => i == 2 ? e with { Kind = TrialEventKinds.StepDetected } : e)).Intact);
    Check("journal d'essai : un événement d'une autre session ne se chaîne pas", () =>
        Refused(() => TrialEventChain.Next(normal[0], proj, Guid.NewGuid(), TrialEventKinds.StepDetected, at, at, "{}")));
    Check("journal d'essai : type inconnu, détail non objet, premier événement autre que session_started : refusés", () =>
        Refused(() => Ev(null, "inconnu")) && Refused(() => Ev(null, TrialEventKinds.StepDetected))
        && Refused(() => Ev(normal[0], TrialEventKinds.StepDetected, "pas du json")) && Refused(() => Ev(normal[0], TrialEventKinds.StepDetected, "[1]")));
    Check("journal d'essai : rien après session_ended ; resumed seulement après interrupted ; pas de second session_started", () =>
        Refused(() => Ev(normal[^1], TrialEventKinds.StepDetected)) && Refused(() => Ev(normal[0], TrialEventKinds.Resumed))
        && Refused(() => Ev(normal[0], TrialEventKinds.SessionStarted)));
    Check("journal d'essai : après interrupted seuls resumed et session_ended sont possibles", () =>
    {
        var interrupted = Session(TrialEventKinds.SessionStarted, TrialEventKinds.Interrupted)[^1];
        return Refused(() => Ev(interrupted, TrialEventKinds.StepDetected)) && !Refused(() => Ev(interrupted, TrialEventKinds.Resumed))
            && !Refused(() => Ev(interrupted, TrialEventKinds.SessionEnded));
    });
    Check("journal d'essai : un journal forgé violant le cycle de vie est détecté même avec des empreintes cohérentes", () =>
    {
        // chain recomputed by an attacker: step after session_ended
        var last = normal[^1];
        var fake = new TrialEvent(proj, sess, 11, TrialEventKinds.StepDetected, at, at, "{}", last.Hash,
            TrialEventChain.Compute(proj, sess, 11, TrialEventKinds.StepDetected, at, at, "{}", last.Hash));
        var v = TrialEventChain.Verify(normal.Append(fake));
        return !v.Intact && v.FirstBrokenSequence == 11 && v.Problem == "transition interdite";
    });
    Check("journal d'essai : reconstitution requise seulement pour une session ouverte (ni terminée ni interrompue)", () =>
        !TrialEventChain.NeedsReconstitution(null) && TrialEventChain.NeedsReconstitution(Session(TrialEventKinds.SessionStarted, TrialEventKinds.StepDetected)[^1])
        && !TrialEventChain.NeedsReconstitution(Session(TrialEventKinds.SessionStarted, TrialEventKinds.Interrupted)[^1])
        && !TrialEventChain.NeedsReconstitution(normal[^1]));
    Check("journal d'essai : empreinte déterministe et sensible à chaque champ", () =>
    {
        var a = TrialEventChain.Compute(proj, sess, 1, "step_detected", at, at, "{}", AuditHash.Genesis);
        return a == TrialEventChain.Compute(proj, sess, 1, "step_detected", at, at, "{}", AuditHash.Genesis)
            && a != TrialEventChain.Compute(proj, sess, 2, "step_detected", at, at, "{}", AuditHash.Genesis)
            && a != TrialEventChain.Compute(proj, sess, 1, "step_detected", at, at, "{\"a\":1}", AuditHash.Genesis)
            && a != TrialEventChain.Compute(Guid.NewGuid(), sess, 1, "step_detected", at, at, "{}", AuditHash.Genesis);
    });
}


// Messages visibles : aucun code technique nu, statuts explicites, libellés du journal (mandat de finalisation, lot UI-1).
{
    Check("messages : un code connu donne une phrase, jamais le code nu, en français et en anglais", () =>
        new[] { "delay_uncertainty_unavailable", "ipdt_requires_parameter_uncertainty", "model_error_too_large", "no_robust_tuning", "optimized_pi_unavailable_on_the_sampled_loop", "structure_unavailable" }
            .All(code => new[] { Loc.French, Loc.English }.All(language =>
            {
                var text = Loc.Lookup(language, UserCodes.Key(code));
                return text != UserCodes.Key(code) && !text.Contains(code) && text.Length > 40 && !text.Contains('_');
            })));
    Check("messages : un code inconnu donne une phrase explicite qui garde la référence", () =>
    {
        var text = UserCodes.Describe("code_invente_absent");
        return text.Contains("code_invente_absent") && text.Length > 60 && text != "code_invente_absent";
    });
    Check("messages : l'argument d'un code (« :a,b ») ne change pas son texte", () =>
        UserCodes.Describe("no_robust_tuning:x,y") == UserCodes.Describe("no_robust_tuning") && UserCodes.Base("no_robust_tuning:x,y") == "no_robust_tuning");
    Check("aptitude : cause lisible d'un refus (pas de code nu), aucune cause pour un état indécidable (l'action l'explique)", () =>
    {
        var unfit = new FamilyFitness("unfit", 0.1, 0.2, "no_robust_tuning:no_tuning_meets_the_objective_on_the_uncertainty_set");
        var undecidable = new FamilyFitness("insufficient_data", null, null, "delay_uncertainty_unavailable");
        var action = FamilyComparisonText.Actions(undecidable);
        return FamilyComparisonText.Cause(unfit).Contains("Aucun réglage") && !FamilyComparisonText.Cause(unfit).Contains("no_robust_tuning")
            && FamilyComparisonText.Cause(undecidable) == "" && action.Contains("retard") && !action.Contains("delay_uncertainty");
    });
    Check("parcours : sans projet, toutes les étapes sont Bloquées", () =>
        StudyJourney.Evaluate(null).All(step => step.ExplicitStatus == StepStatus.Blocked));
    Check("parcours : données seules → Terminé (import), À vérifier (analyse), Non commencé (identification)", () =>
    {
        var steps = StudyJourney.Evaluate(new ProjectFacts(false, 1, 0, 0));
        return steps[0].ExplicitStatus == StepStatus.ToComplete && steps[1].ExplicitStatus == StepStatus.Done && steps[2].ExplicitStatus == StepStatus.ToCheck
            && steps[3].ExplicitStatus == StepStatus.NotStarted && steps[4].ExplicitStatus == StepStatus.Blocked && steps.Skip(5).All(step => step.ExplicitStatus == StepStatus.Blocked);
    });
    Check("parcours : identification sans modèle accepté → validation « À vérifier », étapes aval Bloquées", () =>
    {
        var steps = StudyJourney.Evaluate(new ProjectFacts(true, 1, 1, 0));
        return steps[3].ExplicitStatus == StepStatus.Done && steps[4].ExplicitStatus == StepStatus.ToCheck && steps.Skip(5).All(step => step.ExplicitStatus == StepStatus.Blocked);
    });
    Check("parcours : modèle accepté → « Validé pour le domaine étudié », étapes aval Non commencées (jamais « En cours » sans preuve)", () =>
    {
        var steps = StudyJourney.Evaluate(new ProjectFacts(true, 1, 1, 1));
        return steps[4].ExplicitStatus == StepStatus.Validated && steps.Skip(5).All(step => step.ExplicitStatus == StepStatus.NotStarted)
            && steps.All(step => step.ExplicitStatus is not (StepStatus.InProgress or StepStatus.NotApplicable));
    });
    Check("parcours : tous les modèles acceptés sont obsolètes → « Résultat obsolète », jamais « Validé », aval Bloqué", () =>
    {
        var steps = StudyJourney.Evaluate(new ProjectFacts(true, 1, 1, 2, 2));
        return steps[3].ExplicitStatus == StepStatus.Obsolete && steps[4].ExplicitStatus == StepStatus.Obsolete && steps.Skip(5).All(step => step.ExplicitStatus == StepStatus.Blocked)
            && steps.All(step => step.ExplicitStatus != StepStatus.Validated);
    });
    Check("statuts : chaque statut a un texte français et anglais distincts du code", () =>
        Enum.GetValues<StepStatus>().All(status => StepStatusText.Name(status) != "" && !StepStatusText.Name(status).StartsWith("status.")));
    Check("journal : libellé lisible d'une action connue, repli explicite pour une action inconnue (l'identifiant technique reste dans l'entrée)", () =>
        AuditText.Label("pi.simulation.saved") != "pi.simulation.saved" && !AuditText.Label("pi.simulation.saved").Contains('.')
        && AuditText.Label("action.future").Contains("action.future") && AuditText.Label("action.future").Length > "action.future".Length);
}

Console.WriteLine(failures == 0 ? "Orchestration (dépendances) : tous les contrôles passent." : $"{failures} contrôle(s) en échec.");
return failures == 0 ? 0 : 1;

