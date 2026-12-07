using System.IO;
using Mkr.Core;

namespace Mkr.Desktop;

internal sealed class IdentificationWorkspace(Project project, IImportStore imports, IIdentificationStore studies,
    IIdentificationEngine engine, IPiStore piStore, IPiEngine piEngine, IOpenLoopEngine openLoopEngine,
    IPidPrototypeEngine pidEngine)
{
    public void ExportSheet(string path, IdentificationStudy model, PiStudy tuning, PiSimulationStudy simulation)
    {
        var training = imports.ReadImport(project.Id, model.TrainingId);
        var validation = imports.ReadImport(project.Id, model.ValidationId);
        RequireCurrent(model, tuning, simulation);
        var reviewStore = studies as Mkr.Infrastructure.SqliteProjectStore
            ?? throw new InvalidOperationException(Loc.T("cs.historique_des_validations_indisponible"));
        var reviews = new[] { model.Id, tuning.Id, simulation.Id }
            .SelectMany(id => reviewStore.ReadReviewHistory(project.Id, id)).OrderBy(r => r.RecordedAt).ToArray();
        Mkr.Infrastructure.StudySheet.Export(path, project.Name, model, tuning, simulation,
            training.Summary, validation.Summary, reviews, training.Acquisition, validation.Acquisition,
            imports.ReadLoopBrief(project.Id));
        Audit("study.sheet.exported", Short(model.Id), Loc.T("cs.fiche_pdf_reglage_simulation", Path.GetFileName(path), Short(tuning.Id), Short(simulation.Id)));
    }

    /// <summary>
    /// Traces a sensitive action in the project's append-only audit log. A failure to trace is NOT swallowed: the caller must know that
    /// an action could not be recorded. Unavailable only for stores that are not the SQLite project store (tests of other layers).
    /// </summary>
    private void Audit(string action, string subject, string detail)
    {
        if (studies is IAuditLog log) log.Record(project.Id, CurrentUser.Get().Label, action, subject, detail);
    }

    private async Task<T> Traced<T>(Task<T> task, string action, string subject, Func<T, string> detail)
    {
        var result = await task.ConfigureAwait(false);
        Audit(action, subject, detail(result));
        return result;
    }

    private static string Short(Guid id) => id.ToString()[..8];

    /// <summary>
    /// Records a review step under the identity of the Windows session (never a typed name) and applies the four-eyes rule:
    /// the author of a stage cannot verify or approve it unless the self-review is declared, in which case the record says so.
    /// </summary>
    public ReviewEvent RecordReview(Guid runId, ReviewStage stage, ReviewState? expected, ReviewState next, string reason, string evidence,
        bool acknowledgeSelfReview = false)
    {
        var store = studies as Mkr.Infrastructure.SqliteProjectStore ?? throw new InvalidOperationException(Loc.T("cs.historique_des_validations_indisponible"));
        var identity = CurrentUser.Get().Label;
        var reviewer = ReviewSeparation.ReviewerFor(store.ReadReviewHistory(project.Id, runId), stage, next, identity, acknowledgeSelfReview);
        var recorded = store.RecordReview(project.Id, runId, stage, expected, next, reviewer, reason, evidence);
        Audit("review.recorded", Short(runId), $"{stage} : {next}" + (reviewer != identity ? Loc.T("cs.auto_revue_declaree") : "") + $" · {reason}");
        return recorded;
    }

    public IReadOnlyList<ReviewEvent> ReviewHistory(Guid runId) =>
        (studies as Mkr.Infrastructure.SqliteProjectStore ?? throw new InvalidOperationException(Loc.T("cs.historique_des_validations_indisponible")))
            .ReadReviewHistory(project.Id, runId);

    public IReadOnlyList<ImportSummary> Sources() => imports.ListImports(project.Id);
    public IReadOnlyList<IdentificationStudy> Studies() => studies.ListStudies(project.Id);
    public CsvImport ReadSource(ImportSummary source) => imports.ReadImport(project.Id, source.Id);

    public Task<TrialPreview> PreviewTrialAsync(ImportSummary source, StepColumns columns,
        CancellationToken token)
    {
        var original = imports.ReadImport(project.Id, source.Id);
        if (original.Summary.Sha256 != source.Sha256)
            throw new CsvInputException("preview_provenance");
        return engine.PreviewTrialAsync(new StepImport(original, columns), token);
    }

    private (StepImport, StepImport) ReadTrials(ImportSummary training, StepColumns trainColumns,
        ImportSummary validation, StepColumns valColumns, string mvUnit, string pvUnit,
        StepWindow? trainingWindow, StepWindow? validationWindow)
    {
        var train = new StepImport(imports.ReadImport(project.Id, training.Id), trainColumns, trainingWindow);
        var check = new StepImport(imports.ReadImport(project.Id, validation.Id), valColumns, validationWindow);
        if (TrialIndependence.Check(train.Import.Summary, trainingWindow, check.Import.Summary, validationWindow) is { } refusal)
            throw new CsvInputException(refusal);
        CheckRecordedUnit(train, mvUnit, pvUnit);
        CheckRecordedUnit(check, mvUnit, pvUnit);
        return (train, check);
    }

    /// <summary>Lists the open-loop steps of one stored recording that the estimators would accept.</summary>
    public Task<StepSearch> FindStepsAsync(ImportSummary source, StepColumns columns, string mvUnit, string pvUnit,
        double mvTolerance, double pvTolerance, CancellationToken token)
    {
        var recording = new StepImport(imports.ReadImport(project.Id, source.Id), columns);
        CheckRecordedUnit(recording, mvUnit, pvUnit);
        return engine.FindStepsAsync(recording, mvTolerance, pvTolerance, token);
    }

    /// <summary>
    /// Confronts an ACCEPTED FOPDT model with a new open-loop step. The trial must be independent of both trials that built the model
    /// (another recording, or disjoint windows of the same one), and the model's own acceptance criteria are used.
    /// </summary>
    public Task<ModelDriftReport> CheckModelDriftAsync(IdentificationStudy model, ImportSummary trial, StepColumns columns,
        string mvUnit, string pvUnit, double mvTolerance, double pvTolerance, StepWindow? window, CancellationToken token)
    {
        if (model.Family is not (ModelFamily.FOPDT or ModelFamily.SOPDT or ModelFamily.Integrateur))
            throw new InvalidOperationException(Loc.T("cs.le_controle_de_derive_couvre"));
        if (model.Assessment is not { Accepted: true } assessment)
            throw new ModelNotAcceptedException(Loc.T("cs.seul_un_modele_accepte_a"));
        var recorded = imports.ReadImport(project.Id, trial.Id);
        if (recorded.Summary.Sha256 != trial.Sha256) throw new CsvInputException("preview_provenance");
        foreach (var (id, previousWindow) in new[] { (model.TrainingId, model.TrainingWindow), (model.ValidationId, model.ValidationWindow) })
        {
            var previous = imports.ReadImport(project.Id, id).Summary;
            if (TrialIndependence.Check(previous, previousWindow, recorded.Summary, window) is { } refusal)
                throw new CsvInputException(refusal);
        }
        var step = new StepImport(recorded, columns, window);
        CheckRecordedUnit(step, mvUnit, pvUnit);
        return Traced(engine.CheckModelDriftAsync(model.Family, model.Result, step, mvTolerance, pvTolerance, assessment.Criteria, token),
            "model.drift.checked", Short(model.Id),
            r => $"{model.Family} sur {trial.FileName} : {r.Verdict}" + (r.DriftedParameters.Length > 0 ? " (" + string.Join(", ", r.DriftedParameters) + ")" : ""));
    }

    public Task<CriteriaSuggestion> SuggestCriteriaAsync(ImportSummary training, StepColumns trainColumns,
        ImportSummary validation, StepColumns valColumns, string mvUnit, string pvUnit,
        double mvTolerance, double pvTolerance, CancellationToken token, StepWindow? trainingWindow, StepWindow? validationWindow)
    {
        var (train, check) = ReadTrials(training, trainColumns, validation, valColumns, mvUnit, pvUnit, trainingWindow, validationWindow);
        return engine.SuggestCriteriaAsync(train, check, mvTolerance, pvTolerance, token);
    }

    public Task<ModelComparison> CompareAsync(ImportSummary training, StepColumns trainColumns,
        ImportSummary validation, StepColumns valColumns, string mvUnit, string pvUnit,
        double mvTolerance, double pvTolerance, double maximumRmse, double maximumLag,
        CancellationToken token, StepWindow? trainingWindow, StepWindow? validationWindow)
    {
        var (train, check) = ReadTrials(training, trainColumns, validation, valColumns, mvUnit, pvUnit, trainingWindow, validationWindow);
        return engine.CompareAsync(train, check, mvTolerance, pvTolerance, maximumRmse, maximumLag, token);
    }

    public Task<FamilyComparison?> CompareFamiliesAsync(ImportSummary training, StepColumns trainColumns, ImportSummary validation, StepColumns valColumns, string mvUnit, string pvUnit,
        double mvTolerance, double pvTolerance, double maximumRmse, double maximumLag, IReadOnlyList<string> families, CancellationToken token, StepWindow? trainingWindow, StepWindow? validationWindow)
    {
        var (train, check) = ReadTrials(training, trainColumns, validation, valColumns, mvUnit, pvUnit, trainingWindow, validationWindow);
        return engine.CompareFamiliesAsync(train, check, mvTolerance, pvTolerance, maximumRmse, maximumLag, families, token);
    }

    /// <summary>Runs the ARX / OE identification and saves the run, refusals included (ADR 0007). The saved study is never a tuning.</summary>
    public async Task<ArxStudy> IdentifyArxAsync(ImportSummary training, StepColumns trainColumns,
        ImportSummary validation, StepColumns valColumns, string mvUnit, string pvUnit,
        double mvTolerance, double maximumRmse, CancellationToken token, StepWindow? trainingWindow, StepWindow? validationWindow)
    {
        var (train, check) = ReadTrials(training, trainColumns, validation, valColumns, mvUnit, pvUnit, trainingWindow, validationWindow);
        var result = await engine.IdentifyArxAsync(train, check, mvTolerance, maximumRmse, token);
        token.ThrowIfCancellationRequested();
        var study = new ArxStudy(Guid.NewGuid(), training.Id, validation.Id, trainColumns, valColumns, mvUnit, pvUnit, mvTolerance, maximumRmse,
            DateTimeOffset.UtcNow, result.AlgorithmVersion, result, trainingWindow, validationWindow);
        studies.SaveArxStudy(project.Id, study);
        Audit("arx.saved", Short(study.Id),
            Loc.T("cs.arx_oe_sur", training.FileName, validation.FileName) + (study.IsAccepted ? Loc.T("cs.accepte") : Loc.T("cs.refuse_2") + string.Join(", ", result.Reasons ?? []) + ")"));
        return study;
    }

    public IReadOnlyList<ArxStudy> ArxStudies() => studies.ListArxStudies(project.Id);

    public async Task<IdentificationStudy> CalculateAsync(ModelFamily family, ImportSummary training, StepColumns trainColumns,
        ImportSummary validation, StepColumns valColumns, string mvUnit, string pvUnit,
        double mvTolerance, double pvTolerance, ComparisonCriteria criteria, CancellationToken token,
        StepWindow? trainingWindow = null, StepWindow? validationWindow = null, ModelComparison? comparison = null, bool estimateFitness = false)
    {
        if (comparison is not null && (comparison.Selected != family.ToString() || comparison.Criteria != criteria))
            throw new InvalidOperationException(Loc.T("cs.la_famille_ou_les_criteres"));
        var (train, check) = ReadTrials(training, trainColumns, validation, valColumns, mvUnit, pvUnit, trainingWindow, validationWindow);
        // Every study carries the validation decision; a refused study is kept for traceability but cannot be tuned.
        var (result, assessment, version) = await engine.AssessAsync(family, train, check, mvTolerance, pvTolerance, criteria, token);
        token.ThrowIfCancellationRequested();
        // Fitness for control (F9b) is an ADDITIONAL, opt-in notion of the interactive path: the historical gate decision (identification quality) is never altered, and a caller that
        // does not ask for it keeps the strict NC-02 behaviour (a refused model cannot be tuned).
        if (estimateFitness) assessment = await WithFitnessAsync(family, assessment, train, check, mvTolerance, pvTolerance, criteria, token);
        var libraries = await engine.GetEngineLibrariesAsync(token);
        var study = new IdentificationStudy(Guid.NewGuid(), training.Id, validation.Id, trainColumns, valColumns,
            mvUnit, pvUnit, mvTolerance, pvTolerance, DateTimeOffset.UtcNow, version, result,
            family, trainingWindow, validationWindow, comparison, assessment, libraries);
        study = study with { Dependencies = RecordDependencies(study, training, validation, criteria) };
        studies.SaveStudy(project.Id, study);
        Audit("identification.saved", Short(study.Id),
            $"{family} sur {training.FileName} / {validation.FileName} : " + (assessment.Accepted ? Loc.T("cs.accepte") : Loc.T("cs.refuse_2") + string.Join(", ", assessment.Reasons) + ")"));
        return study;
    }

    /// <summary>Fitness for control (F9b): only when the gate refused for a measured model error (never for missing data). Estimated by the engine from the two independent trials; null when not established
    /// (never throws: an estimate must not hide the refusal it complements).</summary>
    private async Task<ValidationAssessment> WithFitnessAsync(ModelFamily family, ValidationAssessment assessment, StepImport train, StepImport check, double mvTolerance, double pvTolerance,
        ComparisonCriteria criteria, CancellationToken token)
    {
        // Refused for a measured model error only (F9b), or accepted by the gate (F12: the estimated variation then also applies, instead of tuning on the nominal model alone).
        var refusedForModelError = !assessment.Accepted && assessment.Reasons.Length > 0 && assessment.Reasons.All(r => r is "validation_rmse" or "validation_residuals");
        if (!assessment.Accepted && !refusedForModelError) return assessment;
        string failure;
        try
        {
            var partner = family switch { ModelFamily.FOPDT => "SOPDT", ModelFamily.SOPDT => "FOPDT", ModelFamily.Integrateur => "FOPDT", _ => "Integrateur" };
            var comparison = await engine.CompareFamiliesAsync(train, check, mvTolerance, pvTolerance, criteria.MaximumRmse, criteria.MaximumResidualLagOne, [family.ToString(), partner], token);
            var own = comparison?.Fitness?.GetValueOrDefault(family.ToString());
            if (own is null) failure = "no_fitness_in_comparison";
            else if (own.State == "unfit" && !refusedForModelError)
                return assessment with { Fitness = new FitnessAssessment(comparison!.AlgorithmVersion, "unfit", own.EstimatedVariation ?? 0, own.RelativeError, own.Reason) };   // incl. gain sign change (no variation)
            else if (own.EstimatedVariation is not { } variation || own.EstimationFailure is not null) failure = own.EstimationFailure ?? "variation_unavailable";
            else if (refusedForModelError ? own.State == "fit_for_control" : own.State is "compatible" or "unfit")
                return assessment with { Fitness = new FitnessAssessment(comparison!.AlgorithmVersion, own.State, variation, own.RelativeError, own.Reason) };
            else return assessment;      // refused for a measured error and not fit for control: the refusal stands
        }
        catch (Exception error) when (error is not OperationCanceledException) { failure = "engine_error:" + error.GetType().Name; }
        // An estimation failure never disappears silently: a gate-accepted study keeps its acceptance but records that the variation is NOT established (tuning is then shown as non-robust).
        return assessment.Accepted ? assessment with { Fitness = new FitnessAssessment("-", "estimation_failed", 0, null, failure) } : assessment;
    }

    /// <summary>
    /// ADR 0009 / option C: records what this study depends on. Only the PROJECT-wide facet that really is shared — the versions of the algorithms and libraries — enters the
    /// active configuration (appended to its history when it changed, a no-op otherwise); everything that belongs to this study (its own windows, method, columns, tolerances, criteria,
    /// imported data, units) goes into ITS OWN revision/data/assumption fingerprints, so a second study with other choices never obsoletes this one. Nothing is deleted or recomputed here.
    /// </summary>
    private ResultDependencies RecordDependencies(IdentificationStudy study, ImportSummary training, ImportSummary validation, ComparisonCriteria criteria)
    {
        var configuration = ProjectConfiguration.Empty;
        if (studies is IConfigurationHistory history)
        {
            // Project-wide = the versions of the libraries that do the arithmetic (Python, numpy, scipy), identical for every family. The version of the algorithm of a FAMILY (FOPDT, SOPDT, …)
            // is not shared: it belongs to the study's own revision below. Without a report of the libraries nothing is recorded (an unknown value must not look like a change).
            if (study.EngineLibraries is { } libraries)
                history.Apply(project.Id, ConfigurationFacet.AlgorithmVersions, Fingerprint.Of(("libraries", libraries)), CurrentUser.Get().Label, Loc.T("cs.dependances_versions_calcul"));
            configuration = ProjectConfiguration.Replay(history.ListConfiguration(project.Id).Select(record => record.Change));
        }
        var revision = Fingerprint.Of(("family", study.Family.ToString()), ("algorithm", study.EngineVersion), ("trainingColumns", study.TrainingColumns.ToString()), ("validationColumns", study.ValidationColumns.ToString()),
            ("trainingWindow", study.TrainingWindow is { } tw ? FormattableString.Invariant($"{tw.RowStart}-{tw.RowEnd}") : "all"), ("validationWindow", study.ValidationWindow is { } vw ? FormattableString.Invariant($"{vw.RowStart}-{vw.RowEnd}") : "all"),
            ("tolerances", FormattableString.Invariant($"{study.MvTolerance}|{study.PvTolerance}")), ("criteria", FormattableString.Invariant($"{criteria.MaximumRmse}|{criteria.MaximumResidualLagOne}")));
        var data = Fingerprint.Of(("training", training.Sha256), ("validation", validation.Sha256));
        var assumptions = Fingerprint.Of(("mvUnit", study.MvUnit), ("pvUnit", study.PvUnit));
        return ResultDependencies.Capture(ResultKind.Model, configuration, Array.Empty<Guid>(), revision, data, assumptions);
    }

    /// <summary>Plain-language cause and complementary trial for a `fit_baseline` / `fit_response` refusal, or null (never throws: an explanation must not hide the refusal it explains).</summary>
    public async Task<string?> ExplainRefusalAsync(string code, ImportSummary training, StepColumns trainColumns, ImportSummary validation, StepColumns valColumns, string mvUnit, string pvUnit,
        StepWindow? trainingWindow, StepWindow? validationWindow, double mvTolerance, double pvTolerance, CancellationToken token)
    {
        if (code is not ("fit_baseline" or "fit_response")) return null;
        try
        {
            var (train, check) = ReadTrials(training, trainColumns, validation, valColumns, mvUnit, pvUnit, trainingWindow, validationWindow);
            var facts = await engine.ExplainRefusalAsync(train, check, mvTolerance, token);
            return facts is null ? null : RefusalExplanation.Describe(code, facts, pvTolerance);
        }
        catch (Exception error) when (error is not OperationCanceledException) { return null; }
    }

    /// <summary>Orientation of the ESTIMATION trial BEFORE the identification, as plain text ; null when the engine cannot tell (never throws).</summary>
    public async Task<TrialOrientation?> OrientAsync(ImportSummary training, StepColumns trainColumns, string mvUnit, string pvUnit, StepWindow? trainingWindow, double mvTolerance, CancellationToken token)
    {
        try
        {
            var trial = new StepImport(imports.ReadImport(project.Id, training.Id), trainColumns, trainingWindow);
            CheckRecordedUnit(trial, mvUnit, pvUnit);
            return await engine.OrientTrialAsync(trial, mvTolerance, token);
        }
        catch (Exception error) when (error is not OperationCanceledException) { return null; }
    }

    /// <summary>Hint about the family from the orientation of the estimation trial, or null (never throws; only a hint appended under an existing message).</summary>
    public async Task<string?> FamilyHintAsync(ModelFamily family, ImportSummary training, StepColumns trainColumns, ImportSummary validation, StepColumns valColumns, string mvUnit, string pvUnit,
        StepWindow? trainingWindow, StepWindow? validationWindow, double mvTolerance, CancellationToken token)
    {
        var orientation = await OrientAsync(training, trainColumns, mvUnit, pvUnit, trainingWindow, mvTolerance, token);
        return orientation is null ? null : OrientationText.FamilyHint(orientation, family);
    }

    public IReadOnlyList<PiStudy> PiStudies(Guid modelId) => piStore.ListPi(project.Id, modelId);

    /// <summary>Guided tuning for a robustness objective on an accepted model (refused models never reach the engine).</summary>
    public Task<GuidedTuning> RecommendTuningAsync(IdentificationStudy model, string objective, double? processVariationPercent, CancellationToken token)
    {
        model.RequireAcceptedForTuning();
        if (model.Assessment is { Fitness: { State: "unfit" } unfit })
            throw new ModelNotAcceptedException(unfit.Reason == "gain_sign_inconsistent_between_trials" ? Loc.T("cs.gain_change_de_signe") : Loc.T("cs.variation_estimee_trop_grande"));              // F12: no robust tuning exists for the variation estimated from the independent trials
        // Mandat de finalisation §4 : une étude FOPDT/SOPDT sans incertitude du retard (enregistrée avant K-B, ou non estimable) ne reçoit plus la boîte
        // de retard antérieure — la chaîne antérieure a produit des réglages instables en bruit coloré (F36b-2). Consultable, mais à ré-estimer.
        if (model.Family is ModelFamily.FOPDT or ModelFamily.SOPDT && model.Result.DelayUncertaintyHalfWidthSeconds is null)
            throw new ModelNotAcceptedException(Loc.T("cs.etude_sans_incertitude_retard"));
        if (model.Assessment is { Fitness: { AppliesVariation: true } fit })
            processVariationPercent = fit.EffectiveVariationPercent(processVariationPercent);          // automatic (F9b/F12), never lowered by an expert's value
        var notEstablished = model.Assessment is { Fitness.EstimationFailed: true } failed ? failed.Fitness!.Reason : null;
        return Traced(RecommendWithRobustnessFlagAsync(model, objective, processVariationPercent, notEstablished, token), "tuning.guided", Short(model.Id),
            r => r.IsRecommended ? Loc.T("cs.c_s_ms_pire_cas", objective, r.Recommendation!.ResponseSeconds, r.Recommendation.WorstPeakSensitivity)
                                 : $"{objective} : refusé ({string.Join(", ", r.Reasons ?? [])})");
    }

    private async Task<GuidedTuning> RecommendWithRobustnessFlagAsync(IdentificationStudy model, string objective, double? processVariationPercent, string? notEstablished, CancellationToken token)
    {
        var tuning = await piEngine.RecommendTuningAsync(model.Family, model.Result, model.IsAcceptedForTuning, objective, processVariationPercent, token);
        return notEstablished is null ? tuning : tuning with { Warnings = [.. tuning.Warnings ?? [], "variation_estimation_failed:" + notEstablished] };
    }

    /// <summary>Guided tuning from an accepted ARX / OE study (ADR 0008); a refused study or a second-order model is explained, never tuned.</summary>
    public Task<GuidedTuning> RecommendTuningFromArxAsync(ArxStudy study, string objective, double? processVariationPercent, CancellationToken token) =>
        Traced(piEngine.RecommendTuningFromArxAsync(study, objective, processVariationPercent, token), "tuning.guided.arx", Short(study.Id),
            r => r.IsRecommended ? Loc.T("cs.c_s_ms_pire_cas_2", objective, r.Recommendation!.ResponseSeconds, r.Recommendation.WorstPeakSensitivity)
                                 : $"{objective} : refusé ({string.Join(", ", r.Reasons ?? [])})");

    /// <summary>PI for an accepted integrator model: the model gain is the slope in PV units per second per MV unit.</summary>
    public Task<IntegratorPi> CalculateIntegratorPiAsync(IdentificationStudy model, double responseSeconds, CancellationToken token)
    {
        if (model.Family != ModelFamily.Integrateur)
            throw new InvalidOperationException(Loc.T("cs.selectionnez_une_etude_d_integrateur"));
        model.RequireAcceptedForTuning();
        return Traced(piEngine.CalculateIntegratorPiAsync(model.Result.Gain, model.Result.DelaySeconds, responseSeconds, token),
            "integrator.pi.calculated", Short(model.Id), r => Loc.T("cs.c_s_kp_ti_s", responseSeconds, r.Kp, r.TiSeconds));
    }

    /// <summary>Documentary PIDFF values of an integrator PI (PI only, no derivative, no filter). Never qualified.</summary>
    public Task<BlockConversionResult> ConvertIntegratorToPidffAsync(IdentificationStudy model, IntegratorPi tuning, CancellationToken token)
    {
        if (model.Family != ModelFamily.Integrateur) throw new InvalidOperationException(Loc.T("cs.selectionnez_une_etude_d_integrateur"));
        model.RequireAcceptedForTuning();
        return Traced(piEngine.ConvertToPidffAsync(tuning.Kp, tuning.TiSeconds, 0, null, token),
            "block.values.shown", "PIDFF", r => Loc.T("cs.integrateur_3", Short(model.Id)) + (r.Converted ? Loc.T("cs.valeurs_affichees_non_qualifiees_2") : Loc.T("cs.refuse_3") + r.Reason));
    }

    public Task<SopdtPid> CalculateSopdtPidAsync(IdentificationStudy model, double responseSeconds, CancellationToken token)
    {
        if (model.Family != ModelFamily.SOPDT)
            throw new InvalidOperationException(Loc.T("cs.selectionnez_une_etude_du_second"));
        model.RequireAcceptedForTuning();
        return Traced(piEngine.CalculateSopdtPidAsync(model.Result, responseSeconds, token),
            "sopdt.pid.calculated", Short(model.Id), r => Loc.T("cs.c_s_kp_theorique", responseSeconds, r.Ideal.Kp));
    }

    /// <summary>Documentary PIDFF values for one method of a saved PI tuning; only for a model accepted at validation.</summary>
    public Task<BlockConversionResult> ConvertToPidffAsync(IdentificationStudy model, PiStudy tuning, bool simc, CancellationToken token)
    {
        if (model.Family != ModelFamily.FOPDT || tuning.ModelId != model.Id)
            throw new InvalidOperationException(Loc.T("cs.la_conversion_exige_le_reglage"));
        model.RequireAcceptedForTuning();
        var coefficients = simc ? tuning.Result.Simc : tuning.Result.Imc;
        return Traced(piEngine.ConvertToPidffAsync(coefficients.Kp, coefficients.TiSeconds, 0, null, token),
            "block.values.shown", "PIDFF", r => $"{(simc ? "SIMC" : "IMC")} {Short(tuning.Id)} : " + (r.Converted ? Loc.T("cs.valeurs_affichees_non_qualifiees_2") : Loc.T("cs.refuse_3") + r.Reason));
    }

    /// <summary>Documentary PID_INT / PID_Compact values for a saved PI tuning (PI only); the caller supplies every scaling value.</summary>
    public Task<BlockSettingsResult> ConvertToBlockAsync(IdentificationStudy model, PiStudy tuning, bool simc, string block,
        IReadOnlyDictionary<string, object> installation, CancellationToken token)
    {
        if (model.Family != ModelFamily.FOPDT || tuning.ModelId != model.Id)
            throw new InvalidOperationException(Loc.T("cs.la_conversion_exige_le_reglage"));
        model.RequireAcceptedForTuning();
        var coefficients = simc ? tuning.Result.Simc : tuning.Result.Imc;
        var parameters = new Dictionary<string, object>(installation)
        {
            ["kp"] = coefficients.Kp, ["tiSeconds"] = coefficients.TiSeconds, ["tdSeconds"] = 0.0
        };
        return Traced(piEngine.ConvertToBlockAsync(block, parameters, token),
            "block.values.shown", block, r => $"{(simc ? "SIMC" : "IMC")} {Short(tuning.Id)} : " + (r.Converted ? Loc.T("cs.valeurs_affichees_non_qualifiees_2") : Loc.T("cs.refuse_3") + r.Reason));
    }

    private ProjectConfiguration ActiveConfiguration() => studies is IConfigurationHistory history
        ? ProjectConfiguration.Replay(history.ListConfiguration(project.Id).Select(record => record.Change)) : ProjectConfiguration.Empty;

    /// <summary>
    /// Dependencies of a result computed FROM an accepted model (tuning, then simulation): the upstream result, the facets of the active project configuration that the rule table lists
    /// for this kind, and fingerprints of its own inputs. The data and the assumptions are inherited from the model, so a change there reaches the descendants by the upstream chain.
    /// </summary>
    private ResultDependencies Downstream(ResultKind kind, IdentificationStudy model, string revisionInputs, Guid? upstreamResult = null, ResultDependencies? upstreamDependencies = null)
    {
        // A legacy upstream (no recorded dependencies) is « to verify », never tracked: naming it would make this result « missing upstream ».
        var upstream = upstreamResult is { } id
            ? ResultDependencies.Tracked((model.Id, model.Dependencies), (id, upstreamDependencies))
            : ResultDependencies.Tracked((model.Id, model.Dependencies));
        var inherited = upstreamDependencies ?? model.Dependencies;
        return ResultDependencies.Capture(kind, ActiveConfiguration(), upstream, Fingerprint.Of(("kind", kind.ToString()), ("inputs", revisionInputs), ("model", model.Dependencies?.RevisionFingerprint ?? model.Id.ToString())),
            inherited?.DataFingerprint ?? "unknown", inherited?.AssumptionsFingerprint ?? "unknown");
    }

    /// <summary>
    /// Refuses an OPERATIONAL export (study sheet) when any result in the chain is obsolete against the project's active configuration, and says why and what to recompute.
    /// A result recorded before the dependencies existed has none: it is « to verify », not obsolete, so it is not blocked here (it cannot be proven either way).
    /// </summary>
    private static string Describe(ObsolescenceReason? reason) => reason is null ? "" : "(" + reason.Cause + (reason.Facet is { } facet ? " : " + facet : "") + ")";

    private void RequireCurrent(IdentificationStudy model, PiStudy tuning, PiSimulationStudy simulation)
    {
        var nodes = new[] { model.Dependencies?.ToNode(model.Id, ResultKind.Model, model.CalculatedAt), tuning.Dependencies?.ToNode(tuning.Id, ResultKind.Tuning, tuning.CalculatedAt),
                simulation.Dependencies?.ToNode(simulation.Id, ResultKind.Simulation, simulation.CalculatedAt) }.OfType<ResultNode>().ToArray();
        if (nodes.Length == 0) return;
        var obsolete = DependencyEngine.Evaluate(ActiveConfiguration(), nodes).Values.Where(status => status.Status == ResultStatus.Obsolete).ToArray();
        if (obsolete.Length > 0)
            throw new InvalidOperationException(Loc.T("cs.export_bloque_obsolete", obsolete.Length) + " " + Describe(obsolete[0].Reasons.FirstOrDefault()) + " " + (obsolete[0].Action ?? ""));
    }

    public async Task<PiStudy> CalculatePiAsync(IdentificationStudy model, double responseSeconds, CancellationToken token)
    {
        if (model.Family != ModelFamily.FOPDT || model.Result.TauSeconds is not { } tau)
            throw new InvalidOperationException(Loc.T("cs.ce_calcul_pi_exige_une"));
        model.RequireAcceptedForTuning();
        var (result, version) = await piEngine.CalculatePiAsync(model.Result.Gain, tau,
            model.Result.DelaySeconds, responseSeconds, token);
        token.ThrowIfCancellationRequested();
        var study = new PiStudy(Guid.NewGuid(), model.Id, DateTimeOffset.UtcNow, version, result,
            Downstream(ResultKind.Tuning, model, FormattableString.Invariant($"pi|{responseSeconds}|{model.Result.Gain}|{tau}|{model.Result.DelaySeconds}")));
        piStore.SavePi(project.Id, study);
        Audit("pi.saved", Short(study.Id), Loc.T("cs.reglage_pi_theorique_du_modele", Short(model.Id), responseSeconds));
        return study;
    }

    public IReadOnlyList<PiSimulationStudy> Simulations(Guid piId) => piStore.ListSimulations(project.Id, piId);

    public async Task<PiSimulationStudy> SimulateAsync(IdentificationStudy model, PiStudy tuning,
        PiScenario scenario, CancellationToken token)
    {
        if (model.Family != ModelFamily.FOPDT || tuning.ModelId != model.Id)
            throw new InvalidOperationException(Loc.T("cs.la_comparaison_pi_doit_referencer"));
        model.RequireAcceptedForTuning();
        var (result, version) = await piEngine.SimulatePiAsync(model.Result, tuning.Result, scenario, token);
        token.ThrowIfCancellationRequested();
        var study = new PiSimulationStudy(Guid.NewGuid(), tuning.Id, DateTimeOffset.UtcNow, version, scenario, result,
            Dependencies: Downstream(ResultKind.Simulation, model, "simulation|" + System.Text.Json.JsonSerializer.Serialize(scenario), tuning.Id, tuning.Dependencies));
        piStore.SaveSimulation(project.Id, study);
        Audit("pi.simulation.saved", Short(study.Id), Loc.T("cs.simulation_ou_analyse_du_reglage", Short(tuning.Id)));
        return study;
    }

    public async Task<PiSimulationStudy> AnalyzeCombinedAsync(IdentificationStudy model,
        PiStudy tuning, PiScenario scenario, double variationPercent, CancellationToken token)
    {
        if (model.Family != ModelFamily.FOPDT || tuning.ModelId != model.Id)
            throw new InvalidOperationException(Loc.T("cs.la_comparaison_combinee_exige_le"));
        model.RequireAcceptedForTuning();
        var (nominal, nominalVersion) = await piEngine.SimulatePiAsync(
            model.Result, tuning.Result, scenario, token);
        token.ThrowIfCancellationRequested();
        var (combined, combinedVersion) = await piEngine.AnalyzeCombinedAsync(
            model.Result, tuning.Result, scenario, variationPercent, token);
        token.ThrowIfCancellationRequested();
        if (nominalVersion != combinedVersion)
            throw new InvalidDataException(Loc.T("cs.versions_moteur_differentes_pour_le"));
        var study = new PiSimulationStudy(Guid.NewGuid(), tuning.Id, DateTimeOffset.UtcNow,
            nominalVersion, scenario, nominal, combined,
            Downstream(ResultKind.Simulation, model, FormattableString.Invariant($"combined|{variationPercent}|") + System.Text.Json.JsonSerializer.Serialize(scenario), tuning.Id, tuning.Dependencies));
        piStore.SaveSimulation(project.Id, study);
        Audit("pi.simulation.saved", Short(study.Id), Loc.T("cs.simulation_ou_analyse_du_reglage", Short(tuning.Id)));
        return study;
    }

    public async Task<PiSimulationStudy> AnalyzeRobustnessAsync(IdentificationStudy model,
        PiStudy tuning, PiScenario scenario, double variationPercent, CancellationToken token)
    {
        if (model.Family != ModelFamily.FOPDT || tuning.ModelId != model.Id)
            throw new InvalidOperationException(Loc.T("cs.l_analyse_de_robustesse_exige"));
        model.RequireAcceptedForTuning();
        // Nominal simulation and sensitivity are part of one saved study:
        // no partial SQLite write if either calculation fails.
        var (nominal, nominalVersion) = await piEngine.SimulatePiAsync(
            model.Result, tuning.Result, scenario, token);
        token.ThrowIfCancellationRequested();
        var (sensitivity, sensitivityVersion) = await piEngine.AnalyzeRobustnessAsync(
            model.Result, tuning.Result, scenario, variationPercent, token);
        token.ThrowIfCancellationRequested();
        if (nominalVersion != sensitivityVersion)
            throw new InvalidDataException(Loc.T("cs.versions_moteur_differentes_pour_la"));
        var study = new PiSimulationStudy(Guid.NewGuid(), tuning.Id, DateTimeOffset.UtcNow,
            nominalVersion, scenario, nominal, sensitivity,
            Downstream(ResultKind.Simulation, model, FormattableString.Invariant($"robustness|{variationPercent}|") + System.Text.Json.JsonSerializer.Serialize(scenario), tuning.Id, tuning.Dependencies));
        piStore.SaveSimulation(project.Id, study);
        Audit("pi.simulation.saved", Short(study.Id), Loc.T("cs.simulation_ou_analyse_du_reglage", Short(tuning.Id)));
        return study;
    }

    public Task<PiTransferResult> TransferAsync(IdentificationStudy model, PiStudy tuning, bool simc,
        PiScenario scenario, double manual, double at, CancellationToken token)
    {
        if (model.Family != ModelFamily.FOPDT || model.Id != tuning.ModelId)
            throw new InvalidOperationException(Loc.T("cs.le_transfert_pi_exige_le"));
        model.RequireAcceptedForTuning();
        return piEngine.SimulateTransferAsync(model.Result, simc ? tuning.Result.Simc : tuning.Result.Imc,
            scenario, manual, at, token);
    }

    public Task<(PiSimulationResult Result, string EngineVersion)> PreviewPiAsync(
        IdentificationStudy model, PiStudy tuning, PiScenario scenario, CancellationToken token)
    {
        if (model.Family != ModelFamily.FOPDT || tuning.ModelId != model.Id)
            throw new InvalidOperationException(Loc.T("cs.la_reference_pi_doit_provenir"));
        model.RequireAcceptedForTuning();
        return piEngine.SimulatePiAsync(model.Result, tuning.Result, scenario, token);
    }

    public Task<(PidPrototypeResult Result, string EngineVersion)> SimulatePidPrototypeAsync(
        IdentificationStudy model, PiStudy tuning, PidPrototypeCoefficients controller,
        PiScenario scenario, CancellationToken token)
    {
        if (model.Family != ModelFamily.FOPDT || tuning.ModelId != model.Id ||
            model.Result.TauSeconds is not > 0)
            throw new InvalidOperationException(Loc.T("cs.l_essai_pid_exige_un"));
        model.RequireAcceptedForTuning();
        // Explicitly offline, non-persistent prototype. The source model and tune are immutable.
        return pidEngine.SimulatePidPrototypeAsync(model.Result, controller, scenario, token);
    }

    public Task<(OpenLoopResult Result, string EngineVersion)> SimulateOpenLoopAsync(
        IdentificationStudy model, OpenLoopScenario scenario, CancellationToken token)
    {
        if (model.Family != ModelFamily.FOPDT)
            throw new InvalidOperationException(Loc.T("cs.la_simulation_en_boucle_ouverte"));
        return openLoopEngine.SimulateOpenLoopAsync(model.Result, scenario, token);
    }

    private static void CheckRecordedUnit(StepImport source, string mvUnit, string pvUnit)
    {
        if (source.Import.Acquisition is { } acquisition &&
            (source.Columns.TimeColumn != source.Import.Mapping.TimeColumn || source.Columns.MvColumn != "MV" || source.Columns.PvColumn != "PV" ||
             mvUnit != acquisition.CommandUnit || pvUnit != acquisition.ProcessUnit))
            throw new CsvInputException("fit_recorded_mapping");
        var recorded = source.Import.Mapping;
        if ((source.Columns.MvColumn == recorded.ValueColumn && (recorded.Role != "MV" || recorded.Unit != mvUnit)) ||
            (source.Columns.PvColumn == recorded.ValueColumn && (recorded.Role != "PV" || recorded.Unit != pvUnit)))
            throw new CsvInputException("fit_recorded_mapping");
    }
}
