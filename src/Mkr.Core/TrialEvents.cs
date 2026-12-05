using System.Globalization;
using System.Security.Cryptography;
using System.Text;

namespace Mkr.Core;

/// <summary>Closed list of trial event kinds (ADR 0014). An unknown kind is refused, never silently stored or ignored.</summary>
public static class TrialEventKinds
{
    public const string SessionStarted = "session_started";
    public const string StepDetected = "step_detected";
    public const string SaturationEntered = "saturation_entered";
    public const string SaturationLeft = "saturation_left";
    public const string ModeChanged = "mode_changed";
    public const string CommunicationLost = "communication_lost";
    public const string CommunicationRestored = "communication_restored";
    public const string Interrupted = "interrupted";
    public const string Resumed = "resumed";
    public const string SessionEnded = "session_ended";

    public static readonly IReadOnlyList<string> All =
    [
        SessionStarted, StepDetected, SaturationEntered, SaturationLeft, ModeChanged,
        CommunicationLost, CommunicationRestored, Interrupted, Resumed, SessionEnded
    ];
}

/// <summary>
/// One fact about a trial (process fact, not a user action: those go to <see cref="IAuditLog"/>). Sequence starts at 1 and has no gap
/// inside a session. <c>Detail</c> is structured JSON, never localised text. Each event carries the hash of the previous one.
/// </summary>
public sealed record TrialEvent(Guid ProjectId, Guid SessionId, long Sequence, string Kind, DateTimeOffset SourceTime,
    DateTimeOffset RecordedAt, string Detail, string PreviousHash, string Hash);

public sealed record TrialEventVerification(bool Intact, int Events, long? FirstBrokenSequence, string? Problem, string HeadHash);

public static class TrialEventChain
{
    /// <summary>SHA-256 (hex) of the canonical text of an event; fields are length-prefixed so no value can imitate a separator.</summary>
    public static string Compute(Guid projectId, Guid sessionId, long sequence, string kind, DateTimeOffset sourceTime,
        DateTimeOffset recordedAt, string detail, string previousHash)
    {
        static string Field(string value) => value.Length.ToString(CultureInfo.InvariantCulture) + ":" + value;
        var text = string.Join("|", Field(projectId.ToString()), Field(sessionId.ToString()),
            Field(sequence.ToString(CultureInfo.InvariantCulture)), Field(kind),
            Field(sourceTime.UtcDateTime.ToString("O", CultureInfo.InvariantCulture)),
            Field(recordedAt.UtcDateTime.ToString("O", CultureInfo.InvariantCulture)), Field(detail), Field(previousHash));
        return Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(text))).ToLowerInvariant();
    }

    /// <summary>
    /// Builds the event following <paramref name="previous"/> (null for the first event of a session). Refuses an unknown kind, a first
    /// event that is not <c>session_started</c>, any event after <c>session_ended</c>, a <c>resumed</c> not preceded by <c>interrupted</c>,
    /// and a <c>detail</c> that is not a JSON object.
    /// </summary>
    public static TrialEvent Next(TrialEvent? previous, Guid projectId, Guid sessionId, string kind, DateTimeOffset sourceTime,
        DateTimeOffset recordedAt, string detail)
    {
        if (!TrialEventKinds.All.Contains(kind))
            throw new ArgumentException($"Type d'événement d'essai inconnu : {kind}.", nameof(kind));
        if (!IsJsonObject(detail))
            throw new ArgumentException("Le détail d'un événement d'essai est un objet JSON.", nameof(detail));
        if (previous is null)
        {
            if (kind != TrialEventKinds.SessionStarted)
                throw new InvalidOperationException("Le premier événement d'une session est session_started.");
        }
        else
        {
            if (previous.SessionId != sessionId || previous.ProjectId != projectId)
                throw new InvalidOperationException("L'événement précédent appartient à une autre session.");
            Transition(previous.Kind, kind);
        }
        long sequence = previous is null ? 1 : previous.Sequence + 1;
        var before = previous?.Hash ?? AuditHash.Genesis;
        return new TrialEvent(projectId, sessionId, sequence, kind, sourceTime, recordedAt, detail, before,
            Compute(projectId, sessionId, sequence, kind, sourceTime, recordedAt, detail, before));
    }

    /// <summary>Verifies one session's events as read from storage (in any order): sequence 1..n, hashes, lifecycle.</summary>
    public static TrialEventVerification Verify(IEnumerable<TrialEvent> events)
    {
        var list = events.OrderBy(e => e.Sequence).ToList();
        string head = AuditHash.Genesis;
        TrialEvent? previous = null;
        foreach (var e in list)
        {
            string? problem = null;
            if (!TrialEventKinds.All.Contains(e.Kind)) problem = "type inconnu";
            else if (e.Sequence != (previous?.Sequence ?? 0) + 1) problem = "séquence non contiguë";
            else if (previous is not null && (previous.SessionId != e.SessionId || previous.ProjectId != e.ProjectId)) problem = "session ou projet différent";
            else if (e.PreviousHash != (previous?.Hash ?? AuditHash.Genesis)) problem = "chaînage rompu";
            else if (e.Hash != Compute(e.ProjectId, e.SessionId, e.Sequence, e.Kind, e.SourceTime, e.RecordedAt, e.Detail, e.PreviousHash)) problem = "empreinte incorrecte";
            else if (previous is null && e.Kind != TrialEventKinds.SessionStarted) problem = "premier événement différent de session_started";
            else if (previous is not null && !AllowedTransition(previous.Kind, e.Kind)) problem = "transition interdite";
            if (problem is not null)
                return new TrialEventVerification(false, list.Count, e.Sequence, problem, head);
            previous = e;
            head = e.Hash;
        }
        return new TrialEventVerification(true, list.Count, null, null, head);
    }

    /// <summary>Whether a session is open after its last event (neither ended nor interrupted): an abnormal stop is then to be recorded.</summary>
    public static bool NeedsReconstitution(TrialEvent? last) =>
        last is not null && last.Kind != TrialEventKinds.SessionEnded && last.Kind != TrialEventKinds.Interrupted;

    private static bool AllowedTransition(string from, string to) =>
        from != TrialEventKinds.SessionEnded
        && to != TrialEventKinds.SessionStarted
        && (to != TrialEventKinds.Resumed || from == TrialEventKinds.Interrupted)
        && (from != TrialEventKinds.Interrupted || to is TrialEventKinds.Resumed or TrialEventKinds.SessionEnded);

    private static void Transition(string from, string to)
    {
        if (!AllowedTransition(from, to))
            throw new InvalidOperationException($"Transition d'événement d'essai interdite : {from} → {to}.");
    }

    private static bool IsJsonObject(string text)
    {
        try { return System.Text.Json.JsonDocument.Parse(text).RootElement.ValueKind == System.Text.Json.JsonValueKind.Object; }
        catch (System.Text.Json.JsonException) { return false; }
    }
}

/// <summary>Persistent, append-only trial event journal (ADR 0014). A failure to record is never swallowed.</summary>
public interface ITrialEventLog
{
    /// <summary>Appends the next event of a session (the first must be session_started); refuses an unknown kind or a forbidden transition.</summary>
    TrialEvent Record(Guid projectId, Guid sessionId, string kind, DateTimeOffset sourceTime, string detail);
    IReadOnlyList<TrialEvent> ListEvents(Guid sessionId);
    IReadOnlyList<Guid> Sessions(Guid projectId);
    TrialEventVerification VerifyEvents(Guid sessionId);
}

/// <summary>Binds one session of the journal to the callback an acquisition expects (kind, source time, JSON detail).</summary>
public sealed class TrialJournalSession(ITrialEventLog log, Guid projectId, Guid sessionId)
{
    public Guid SessionId { get; } = sessionId;

    public void Record(string kind, DateTimeOffset sourceTime, string detail) => log.Record(projectId, SessionId, kind, sourceTime, detail);

    /// <summary>
    /// Reopens an interrupted session: appends <c>resumed</c> (refused unless the last event is <c>interrupted</c>). A session left open by an abnormal stop
    /// (neither ended nor interrupted) first receives a reconstitution <c>interrupted</c>, marked as such, so the sequence stays truthful.
    /// </summary>
    public void Resume(DateTimeOffset sourceTime, string detail)
    {
        var last = log.ListEvents(SessionId).LastOrDefault();
        if (TrialEventChain.NeedsReconstitution(last))
            log.Record(projectId, SessionId, TrialEventKinds.Interrupted, sourceTime, "{\"reconstituted\":true,\"cause\":\"abnormal_stop\"}");
        log.Record(projectId, SessionId, TrialEventKinds.Resumed, sourceTime, detail);
    }
}
