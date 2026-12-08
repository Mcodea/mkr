using System.IO;
using System.Security.Cryptography;
using Mkr.Core;

namespace Mkr.Desktop;

internal sealed class CsvWorkspace(Project project, IImportStore store, ICsvEngine engine)
{
    private const int MaxBytes = 1_048_576;
    private byte[]? _original;
    private string? _fileName;
    private string? _delimiter;

    public string ProjectName => project.Name;

    /// <summary>Automatic diagnosis (saturation, possible sensor dropout, clock) of an import's mapped column; null if the engine has none for this role or fails (the counts shown by the analysis stay valid).</summary>
    public async Task<SignalDiagnosis?> DiagnoseAsync(CsvImport import, CancellationToken token)
    {
        try { return await engine.DiagnoseAsync(import.Original, import.Delimiter, import.Mapping, import.Format, token); }
        catch (Exception error) when (error is InvalidDataException or CsvInputException or TimeoutException or IOException) { return null; }
    }

    private void Audit(string action, string subject, string detail)
    {
        if (store is IAuditLog log) log.Record(project.Id, CurrentUser.Get().Label, action, subject, detail);
    }

    public bool HasAuditLog => store is IAuditLog;
    public IReadOnlyList<AuditEntry> AuditEntries() => store is IAuditLog log ? log.List(project.Id) : [];
    /// <summary>Writes the audit log as JSON Lines; the export itself is then traced (after, so it is not part of the exported chain).</summary>
    public AuditVerification ExportAudit(string path)
    {
        if (store is not IAuditLog log) throw new InvalidOperationException(Loc.T("cs.journal_indisponible_pour_ce_stockage"));
        var entries = log.List(project.Id);
        var verification = log.Verify(project.Id);
        File.WriteAllText(path, AuditExport.Write(project.Id, project.Name, entries, DateTimeOffset.UtcNow), new System.Text.UTF8Encoding(false));
        Audit("audit.exported", Path.GetFileName(path), Loc.T("cs.entree_s_empreinte_de_tete", entries.Count, verification.HeadHash) + (verification.Intact ? "" : Loc.T("cs.chaine_rompue_a_l_export")));
        return verification;
    }

    public bool HasTrialJournal => store is ITrialEventLog;
    /// <summary>Opens a new session of the trial event journal for an acquisition; null if the storage has none (the acquisition then records nothing, which the window states).</summary>
    public TrialJournalSession? StartTrialSession() => store is ITrialEventLog log ? new TrialJournalSession(log, project.Id, Guid.NewGuid()) : null;
    public IReadOnlyList<(Guid Session, IReadOnlyList<TrialEvent> Events)> TrialSessions() =>
        store is ITrialEventLog log ? log.Sessions(project.Id).Select(id => (id, log.ListEvents(id))).ToList() : [];
    public TrialEventVerification? VerifyTrialSession(Guid session) => store is ITrialEventLog log ? log.VerifyEvents(session) : null;
    public AuditVerification? VerifyAudit() => store is IAuditLog log ? log.Verify(project.Id) : null;
    public LoopBrief ReadLoopBrief() => store.ReadLoopBrief(project.Id);
    public void SaveLoopBrief(LoopBrief brief)
    {
        store.SaveLoopBrief(project.Id, brief);
        Audit("loop.brief.saved", brief.Tag, Loc.T("cs.grandeur_objectif", brief.ControlledQuantity, brief.Objective));
    }
    public IReadOnlyList<ImportSummary> List() => store.ListImports(project.Id);
    public CsvImport Open(Guid id) => store.ReadImport(project.Id, id);

    public async Task<CsvResult> InspectAsync(string path, string delimiter, CancellationToken token)
    {
        _original = null;
        await using var stream = File.OpenRead(path);
        var buffer = new byte[MaxBytes + 1];
        var read = await stream.ReadAtLeastAsync(buffer, buffer.Length, false, token);
        if (read > MaxBytes)
            throw new CsvInputException("csv_limit");
        var original = buffer[..read];
        var result = await engine.InspectAsync(original, delimiter, token);
        _original = original;
        _fileName = Path.GetFileName(path);
        _delimiter = delimiter;
        return result;
    }

    public async Task<CsvImport> SaveCaptureAsync(IReadOnlyList<AcquiredSample> samples, AcquisitionOrigin origin, CancellationToken token)
    {
        var import = await Mkr.Infrastructure.AcquisitionArchive.SaveAsync(project.Id, store, engine, samples, origin, token);
        Audit(origin.Session is null ? "acquisition.saved" : "acquisition.segment.saved", import.Summary.FileName,
            Loc.T("cs.mesures", import.Summary.Sha256[..12], samples.Count, origin.Describe()));
        return import;
    }

    public async Task<CsvImport> AnalyzeAndSaveAsync(CsvMapping mapping, CancellationToken token, CsvFormat? format = null)
    {
        var original = _original ?? throw new InvalidOperationException(Loc.T("cs.aucun_csv_charge"));
        if (format is { Decimal: "," } && _delimiter == ",")
            throw new CsvInputException("csv_format");
        format = format is { IsDefault: true } ? null : format;
        var (result, version) = await engine.AnalyzeAsync(original, _delimiter!, mapping, token, format);
        token.ThrowIfCancellationRequested();
        var summary = new ImportSummary(Guid.NewGuid(), _fileName!, Convert.ToHexString(SHA256.HashData(original)), DateTimeOffset.UtcNow);
        var import = new CsvImport(summary, _delimiter!, mapping, result, version, original, Format: format);
        store.SaveImport(project.Id, import);
        Audit("import.saved", summary.FileName, Loc.T("cs.colonne", summary.Sha256[..12], mapping.ValueColumn, mapping.Role, mapping.Unit));
        _original = null;
        return import;
    }
}
