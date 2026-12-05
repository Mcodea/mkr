using System.Globalization;
using System.Security.Cryptography;
using System.Text.Json;
using Microsoft.Data.Sqlite;
using Mkr.Core;

namespace Mkr.Infrastructure;

public sealed class SqliteProjectStore : IProjectStore, IImportStore, IIdentificationStore, IPiStore, IAuditLog, IConfigurationHistory, ITrialEventLog
{
    private readonly string _connectionString;

    /// <summary>Newest schema this build understands (PRAGMA user_version).</summary>
    public const long CurrentSchemaVersion = 13;

    /// <summary>
    /// A project database older than the current schema is copied, with the SQLite online backup API (consistent even while the file is
    /// open), to "{path}.backup-v{version}-{UTC time}" BEFORE any migration; the migration comments refer to this copy as the rollback. A new or
    /// empty database, and a database already at the current schema, are not copied. A failure to back up stops the migration: nothing is migrated without it.
    /// </summary>
    private static void BackupBeforeMigration(string path)
    {
        if (!File.Exists(path) || new FileInfo(path).Length == 0) return;
        using var source = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = path, Pooling = false }.ToString());
        source.Open();
        using var probe = source.CreateCommand();
        probe.CommandText = "PRAGMA user_version";
        var version = (long)probe.ExecuteScalar()!;
        if (version >= CurrentSchemaVersion) return;
        var backup = $"{path}.backup-v{version}-{DateTime.UtcNow:yyyyMMddHHmmssfff}";
        using var destination = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = backup, Pooling = false }.ToString());
        destination.Open();
        source.BackupDatabase(destination);
    }

    public SqliteProjectStore(string path)
    {
        BackupBeforeMigration(path);
        _connectionString = new SqliteConnectionStringBuilder { DataSource = path, Pooling = false, ForeignKeys = true }.ToString();
        using var connection = Open();
        using var transaction = connection.BeginTransaction();
        using var command = connection.CreateCommand();
        command.Transaction = transaction;
        command.CommandText = "PRAGMA user_version";
        var version = (long)command.ExecuteScalar()!;
        switch (version)
        {
            case 0:
                command.CommandText = """
                    CREATE TABLE projects (
                        id TEXT PRIMARY KEY NOT NULL,
                        name TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    );
                    PRAGMA user_version = 1;
                    """;
                command.ExecuteNonQuery();
                goto case 1;
            case 1:
                command.CommandText = """
                    ALTER TABLE projects ADD COLUMN description TEXT NOT NULL DEFAULT '';
                    CREATE TABLE csv_imports (
                        id TEXT PRIMARY KEY NOT NULL,
                        project_id TEXT NOT NULL REFERENCES projects(id),
                        file_name TEXT NOT NULL,
                        sha256 TEXT NOT NULL,
                        imported_at TEXT NOT NULL,
                        original BLOB NOT NULL,
                        metadata TEXT NOT NULL
                    );
                    CREATE INDEX csv_imports_project ON csv_imports(project_id, imported_at, id);
                    PRAGMA user_version = 2;
                    """;
                command.ExecuteNonQuery();
                goto case 2;
            case 2:
                command.CommandText = """
                    CREATE TABLE fopdt_studies (
                        id TEXT PRIMARY KEY NOT NULL,
                        project_id TEXT NOT NULL REFERENCES projects(id),
                        training_id TEXT NOT NULL REFERENCES csv_imports(id),
                        validation_id TEXT NOT NULL REFERENCES csv_imports(id),
                        created_at TEXT NOT NULL,
                        metadata TEXT NOT NULL,
                        CHECK(training_id <> validation_id)
                    );
                    CREATE INDEX fopdt_studies_project ON fopdt_studies(project_id, created_at, id);
                    PRAGMA user_version = 3;
                    """;
                command.ExecuteNonQuery();
                goto case 3;
            case 3:
                command.CommandText = """
                    ALTER TABLE fopdt_studies RENAME TO identification_studies;
                    DROP INDEX fopdt_studies_project;
                    CREATE INDEX identification_studies_project ON identification_studies(project_id, created_at, id);
                    PRAGMA user_version = 4;
                    """;
                command.ExecuteNonQuery();
                goto case 4;
            case 4:
                command.CommandText = """
                    CREATE TABLE pi_studies (
                        id TEXT PRIMARY KEY NOT NULL,
                        model_id TEXT NOT NULL REFERENCES identification_studies(id),
                        created_at TEXT NOT NULL,
                        metadata TEXT NOT NULL
                    );
                    CREATE INDEX pi_studies_model ON pi_studies(model_id, created_at, id);
                    PRAGMA user_version = 5;
                    """;
                command.ExecuteNonQuery();
                goto case 5;
            case 5:
                command.CommandText = """
                    CREATE TABLE pi_simulations (
                        id TEXT PRIMARY KEY NOT NULL,
                        pi_id TEXT NOT NULL REFERENCES pi_studies(id),
                        created_at TEXT NOT NULL,
                        metadata TEXT NOT NULL
                    );
                    CREATE INDEX pi_simulations_pi ON pi_simulations(pi_id, created_at, id);
                    PRAGMA user_version = 6;
                    """;
                command.ExecuteNonQuery();
                goto case 6;
            case 6:
                command.CommandText = """
                    CREATE TABLE study_reviews (
                        sequence INTEGER PRIMARY KEY,
                        project_id TEXT NOT NULL REFERENCES projects(id),
                        run_id TEXT NOT NULL, stage TEXT NOT NULL, state TEXT NOT NULL,
                        reviewer TEXT NOT NULL, reason TEXT NOT NULL, evidence TEXT NOT NULL,
                        recorded_at TEXT NOT NULL
                    );
                    CREATE INDEX study_review_history ON study_reviews(project_id, run_id, stage, sequence);
                    PRAGMA user_version = 7;
                    """;
                command.ExecuteNonQuery();
                goto case 7;
            case 7:
                command.CommandText = """
                    ALTER TABLE projects ADD COLUMN loop_tag TEXT NOT NULL DEFAULT '';
                    ALTER TABLE projects ADD COLUMN controlled_quantity TEXT NOT NULL DEFAULT '';
                    ALTER TABLE projects ADD COLUMN operating_point TEXT NOT NULL DEFAULT '';
                    ALTER TABLE projects ADD COLUMN control_objective TEXT NOT NULL DEFAULT '';
                    PRAGMA user_version = 8;
                    """;
                command.ExecuteNonQuery();
                break;
            case 8:
            case 9:
            case 10:
            case 11:
            case 12:
            case 13:
                break;
            default:
                throw new InvalidDataException($"Version SQLite MKR non prise en charge : {version}.");
        }

        transaction.Commit();
        MigrateToVersion9(path);
        MigrateToVersion10(path);
        MigrateToVersion11(path);
        MigrateToVersion12(path);
        MigrateToVersion13(path);
    }

    /// <summary>
    /// Migration 9 (ADR 0004): two trials of one recording may be estimation and validation of a study,
    /// provided both source ranges are recorded and differ. The table is rebuilt with the official SQLite
    /// procedure (foreign keys off, copy, drop, rename, foreign_key_check) because a CHECK cannot be altered.
    /// Studies and every child table are preserved row for row. Rollback: restore the project database backup;
    /// an older MKR refuses user_version 9 instead of misreading it.
    /// </summary>
    private static void MigrateToVersion9(string path)
    {
        var connectionString = new SqliteConnectionStringBuilder { DataSource = path, Pooling = false, ForeignKeys = false }.ToString();
        using var connection = new SqliteConnection(connectionString);
        connection.Open();
        using var transaction = connection.BeginTransaction();
        using var command = connection.CreateCommand();
        command.Transaction = transaction;
        command.CommandText = "PRAGMA user_version";
        if ((long)command.ExecuteScalar()! != 8)
            return;
        command.CommandText = """
            CREATE TABLE identification_studies_v9 (
                id TEXT PRIMARY KEY NOT NULL,
                project_id TEXT NOT NULL REFERENCES projects(id),
                training_id TEXT NOT NULL REFERENCES csv_imports(id),
                validation_id TEXT NOT NULL REFERENCES csv_imports(id),
                created_at TEXT NOT NULL,
                metadata TEXT NOT NULL,
                CHECK(training_id <> validation_id OR (
                    json_extract(metadata, '$.TrainingWindow') IS NOT NULL
                    AND json_extract(metadata, '$.ValidationWindow') IS NOT NULL
                    AND json_extract(metadata, '$.TrainingWindow') <> json_extract(metadata, '$.ValidationWindow')))
            );
            INSERT INTO identification_studies_v9 (id, project_id, training_id, validation_id, created_at, metadata)
                SELECT id, project_id, training_id, validation_id, created_at, metadata FROM identification_studies;
            DROP TABLE identification_studies;
            ALTER TABLE identification_studies_v9 RENAME TO identification_studies;
            CREATE INDEX identification_studies_project ON identification_studies(project_id, created_at, id);
            """;
        command.ExecuteNonQuery();
        command.CommandText = "PRAGMA foreign_key_check";
        using (var violations = command.ExecuteReader())
            if (violations.Read())
                throw new InvalidDataException("La migration SQLite 9 a révélé une référence orpheline : migration annulée.");
        command.CommandText = "PRAGMA user_version = 9";
        command.ExecuteNonQuery();
        transaction.Commit();
    }

    /// <summary>
    /// Migration 10: append-only audit log with a hash chain. UPDATE and DELETE are refused by triggers (defence in depth:
    /// a user with full access to the file can still drop them, which the chain verification would then reveal).
    /// Rollback: restore the project database backup; an older MKR refuses user_version 10.
    /// </summary>
    private static void MigrateToVersion10(string path)
    {
        var connectionString = new SqliteConnectionStringBuilder { DataSource = path, Pooling = false, ForeignKeys = true }.ToString();
        using var connection = new SqliteConnection(connectionString);
        connection.Open();
        using var transaction = connection.BeginTransaction();
        using var command = connection.CreateCommand();
        command.Transaction = transaction;
        command.CommandText = "PRAGMA user_version";
        if ((long)command.ExecuteScalar()! != 9)
            return;
        command.CommandText = """
            CREATE TABLE audit_events (
                project_id TEXT NOT NULL REFERENCES projects(id),
                sequence INTEGER NOT NULL,
                at TEXT NOT NULL,
                actor TEXT NOT NULL,
                action TEXT NOT NULL,
                subject TEXT NOT NULL,
                detail TEXT NOT NULL,
                previous_hash TEXT NOT NULL,
                hash TEXT NOT NULL,
                PRIMARY KEY (project_id, sequence)
            );
            CREATE TRIGGER audit_events_no_update BEFORE UPDATE ON audit_events
                BEGIN SELECT RAISE(ABORT, 'audit_events est en ajout seul'); END;
            CREATE TRIGGER audit_events_no_delete BEFORE DELETE ON audit_events
                BEGIN SELECT RAISE(ABORT, 'audit_events est en ajout seul'); END;
            PRAGMA user_version = 10;
            """;
        command.ExecuteNonQuery();
        transaction.Commit();
    }

    /// <summary>
    /// Migration 12 (ADR 0009): additive, append-only history of configuration changes (the dependencies of results). No existing table is modified ;
    /// results recorded before it carry no dependency record and are "to verify", never obsolete. The table refuses UPDATE and DELETE (triggers), like the audit log's intent.
    /// Rollback: restore the project database backup; an older MKR refuses user_version 12.
    /// </summary>
    private static void MigrateToVersion12(string path)
    {
        var connectionString = new SqliteConnectionStringBuilder { DataSource = path, Pooling = false, ForeignKeys = true }.ToString();
        using var connection = new SqliteConnection(connectionString);
        connection.Open();
        using var transaction = connection.BeginTransaction();
        using var command = connection.CreateCommand();
        command.Transaction = transaction;
        command.CommandText = "PRAGMA user_version";
        if ((long)command.ExecuteScalar()! != 11)
            return;
        command.CommandText = """
            CREATE TABLE configuration_versions (
                project_id TEXT NOT NULL REFERENCES projects(id),
                sequence INTEGER NOT NULL CHECK(sequence >= 1),
                facet TEXT NOT NULL,
                previous_fingerprint TEXT,
                fingerprint TEXT NOT NULL CHECK(length(fingerprint) > 0),
                at TEXT NOT NULL,
                actor TEXT NOT NULL,
                reason TEXT,
                previous_hash TEXT NOT NULL,
                hash TEXT NOT NULL,
                PRIMARY KEY (project_id, sequence)
            );
            CREATE TRIGGER configuration_versions_no_update BEFORE UPDATE ON configuration_versions BEGIN SELECT RAISE(ABORT, 'configuration_versions est en ajout seul'); END;
            CREATE TRIGGER configuration_versions_no_delete BEFORE DELETE ON configuration_versions BEGIN SELECT RAISE(ABORT, 'configuration_versions est en ajout seul'); END;
            PRAGMA user_version = 12;
            """;
        command.ExecuteNonQuery();
        transaction.Commit();
    }

    /// <summary>
    /// Migration 13 (ADR 0014): additive, append-only journal of trial events (process facts of an acquisition session: start, step, saturation, mode,
    /// communication loss, interruption, resumption, end), distinct from the audit log of user actions. No existing table is modified. UPDATE and DELETE are
    /// refused by triggers; every session has its own hash chain. Rollback: restore the project database backup; an older MKR refuses user_version 13.
    /// </summary>
    private static void MigrateToVersion13(string path)
    {
        var connectionString = new SqliteConnectionStringBuilder { DataSource = path, Pooling = false, ForeignKeys = true }.ToString();
        using var connection = new SqliteConnection(connectionString);
        connection.Open();
        using var transaction = connection.BeginTransaction();
        using var command = connection.CreateCommand();
        command.Transaction = transaction;
        command.CommandText = "PRAGMA user_version";
        if ((long)command.ExecuteScalar()! != 12)
            return;
        command.CommandText = """
            CREATE TABLE trial_events (
                project_id TEXT NOT NULL REFERENCES projects(id),
                session_id TEXT NOT NULL,
                sequence INTEGER NOT NULL CHECK(sequence >= 1),
                kind TEXT NOT NULL,
                source_time TEXT NOT NULL,
                recorded_at TEXT NOT NULL,
                detail TEXT NOT NULL CHECK(json_valid(detail)),
                previous_hash TEXT NOT NULL,
                hash TEXT NOT NULL,
                PRIMARY KEY (session_id, sequence)
            );
            CREATE INDEX trial_events_project ON trial_events(project_id, session_id, sequence);
            CREATE TRIGGER trial_events_no_update BEFORE UPDATE ON trial_events BEGIN SELECT RAISE(ABORT, 'trial_events est en ajout seul'); END;
            CREATE TRIGGER trial_events_no_delete BEFORE DELETE ON trial_events BEGIN SELECT RAISE(ABORT, 'trial_events est en ajout seul'); END;
            PRAGMA user_version = 13;
            """;
        command.ExecuteNonQuery();
        transaction.Commit();
    }

    public TrialEvent Record(Guid projectId, Guid sessionId, string kind, DateTimeOffset sourceTime, string detail)
    {
        using var connection = Open();
        using var transaction = connection.BeginTransaction(deferred: false);
        var previous = ReadSession(connection, transaction, sessionId).LastOrDefault();
        if (previous is not null && previous.ProjectId != projectId)
            throw new InvalidOperationException("Cette session appartient à un autre projet.");
        var next = TrialEventChain.Next(previous, projectId, sessionId, kind, sourceTime, DateTimeOffset.UtcNow, detail);
        using var command = connection.CreateCommand();
        command.Transaction = transaction;
        command.CommandText = """
            INSERT INTO trial_events (project_id, session_id, sequence, kind, source_time, recorded_at, detail, previous_hash, hash)
            SELECT $project, $session, $sequence, $kind, $source, $recorded, $detail, $prev, $hash
            WHERE EXISTS (SELECT 1 FROM projects WHERE id = $project)
            """;
        command.Parameters.AddWithValue("$project", projectId.ToString());
        command.Parameters.AddWithValue("$session", sessionId.ToString());
        command.Parameters.AddWithValue("$sequence", next.Sequence);
        command.Parameters.AddWithValue("$kind", next.Kind);
        command.Parameters.AddWithValue("$source", next.SourceTime.UtcDateTime.ToString("O", System.Globalization.CultureInfo.InvariantCulture));
        command.Parameters.AddWithValue("$recorded", next.RecordedAt.UtcDateTime.ToString("O", System.Globalization.CultureInfo.InvariantCulture));
        command.Parameters.AddWithValue("$detail", next.Detail);
        command.Parameters.AddWithValue("$prev", next.PreviousHash);
        command.Parameters.AddWithValue("$hash", next.Hash);
        if (command.ExecuteNonQuery() != 1) throw new InvalidDataException("Projet inconnu : événement d'essai refusé.");
        transaction.Commit();
        return next;
    }

    public IReadOnlyList<TrialEvent> ListEvents(Guid sessionId)
    {
        using var connection = Open();
        return ReadSession(connection, null, sessionId);
    }

    public IReadOnlyList<Guid> Sessions(Guid projectId)
    {
        using var connection = Open();
        using var command = connection.CreateCommand();
        command.CommandText = "SELECT session_id FROM trial_events WHERE project_id=$project GROUP BY session_id ORDER BY MIN(recorded_at), session_id";
        command.Parameters.AddWithValue("$project", projectId.ToString());
        var sessions = new List<Guid>();
        using var reader = command.ExecuteReader();
        while (reader.Read()) sessions.Add(Guid.Parse(reader.GetString(0)));
        return sessions;
    }

    public TrialEventVerification VerifyEvents(Guid sessionId) => TrialEventChain.Verify(ListEvents(sessionId));

    private static List<TrialEvent> ReadSession(SqliteConnection connection, SqliteTransaction? transaction, Guid sessionId)
    {
        using var command = connection.CreateCommand();
        command.Transaction = transaction;
        command.CommandText = "SELECT project_id, sequence, kind, source_time, recorded_at, detail, previous_hash, hash FROM trial_events WHERE session_id=$session ORDER BY sequence";
        command.Parameters.AddWithValue("$session", sessionId.ToString());
        var events = new List<TrialEvent>();
        using var reader = command.ExecuteReader();
        while (reader.Read())
            events.Add(new TrialEvent(Guid.Parse(reader.GetString(0)), sessionId, reader.GetInt64(1), reader.GetString(2),
                DateTimeOffset.Parse(reader.GetString(3), System.Globalization.CultureInfo.InvariantCulture, System.Globalization.DateTimeStyles.RoundtripKind),
                DateTimeOffset.Parse(reader.GetString(4), System.Globalization.CultureInfo.InvariantCulture, System.Globalization.DateTimeStyles.RoundtripKind),
                reader.GetString(5), reader.GetString(6), reader.GetString(7)));
        return events;
    }

    public ConfigurationRecord? Apply(Guid projectId, ConfigurationFacet facet, string fingerprint, string actor, string? reason)
    {
        if (string.IsNullOrWhiteSpace(fingerprint)) throw new ArgumentException("Empreinte requise.", nameof(fingerprint));
        using var connection = Open();
        using var transaction = connection.BeginTransaction(deferred: false);
        using var command = connection.CreateCommand();
        command.Transaction = transaction;
        command.CommandText = "SELECT fingerprint FROM configuration_versions WHERE project_id=$project AND facet=$facet ORDER BY sequence DESC LIMIT 1";
        command.Parameters.AddWithValue("$project", projectId.ToString());
        command.Parameters.AddWithValue("$facet", facet.ToString());
        var active = command.ExecuteScalar() as string;
        if (active == fingerprint) return null;
        command.Parameters.Clear();
        command.CommandText = "SELECT sequence, hash FROM configuration_versions WHERE project_id=$project ORDER BY sequence DESC LIMIT 1";
        command.Parameters.AddWithValue("$project", projectId.ToString());
        long sequence = 1; var previousHash = AuditHash.Genesis;
        using (var reader = command.ExecuteReader())
            if (reader.Read()) { sequence = reader.GetInt64(0) + 1; previousHash = reader.GetString(1); }
        var change = new ConfigurationChange(facet, active, fingerprint, DateTimeOffset.UtcNow, actor, reason);
        var hash = ConfigurationHash.Compute(projectId, sequence, change, previousHash);
        command.Parameters.Clear();
        command.CommandText = """
            INSERT INTO configuration_versions (project_id, sequence, facet, previous_fingerprint, fingerprint, at, actor, reason, previous_hash, hash)
            SELECT $project, $sequence, $facet, $prevfp, $fp, $at, $actor, $reason, $prev, $hash
            WHERE EXISTS (SELECT 1 FROM projects WHERE id = $project)
            """;
        command.Parameters.AddWithValue("$project", projectId.ToString());
        command.Parameters.AddWithValue("$sequence", sequence);
        command.Parameters.AddWithValue("$facet", facet.ToString());
        command.Parameters.AddWithValue("$prevfp", (object?)active ?? DBNull.Value);
        command.Parameters.AddWithValue("$fp", fingerprint);
        command.Parameters.AddWithValue("$at", change.At.UtcDateTime.ToString("O", System.Globalization.CultureInfo.InvariantCulture));
        command.Parameters.AddWithValue("$actor", actor);
        command.Parameters.AddWithValue("$reason", (object?)reason ?? DBNull.Value);
        command.Parameters.AddWithValue("$prev", previousHash);
        command.Parameters.AddWithValue("$hash", hash);
        if (command.ExecuteNonQuery() != 1) throw new InvalidDataException("Projet inconnu : changement de configuration refusé.");
        transaction.Commit();
        return new ConfigurationRecord(sequence, change, previousHash, hash);
    }

    public IReadOnlyList<ConfigurationRecord> ListConfiguration(Guid projectId)
    {
        using var connection = Open();
        using var command = connection.CreateCommand();
        command.CommandText = "SELECT sequence, facet, previous_fingerprint, fingerprint, at, actor, reason, previous_hash, hash FROM configuration_versions WHERE project_id=$project ORDER BY sequence";
        command.Parameters.AddWithValue("$project", projectId.ToString());
        var records = new List<ConfigurationRecord>();
        using var reader = command.ExecuteReader();
        while (reader.Read())
        {
            var change = new ConfigurationChange(Enum.Parse<ConfigurationFacet>(reader.GetString(1)), reader.IsDBNull(2) ? null : reader.GetString(2), reader.GetString(3),
                DateTimeOffset.Parse(reader.GetString(4), System.Globalization.CultureInfo.InvariantCulture, System.Globalization.DateTimeStyles.RoundtripKind),
                reader.GetString(5), reader.IsDBNull(6) ? null : reader.GetString(6));
            records.Add(new ConfigurationRecord(reader.GetInt64(0), change, reader.GetString(7), reader.GetString(8)));
        }
        return records;
    }

    public ConfigurationVerification VerifyConfiguration(Guid projectId)
    {
        var records = ListConfiguration(projectId);
        var expectedPrevious = AuditHash.Genesis;
        long expectedSequence = 1;
        foreach (var record in records)
        {
            if (record.Sequence != expectedSequence || record.PreviousHash != expectedPrevious ||
                record.Hash != ConfigurationHash.Compute(projectId, record.Sequence, record.Change, record.PreviousHash))
                return new ConfigurationVerification(false, records.Count, record.Sequence, records.Count > 0 ? records[^1].Hash : AuditHash.Genesis);
            expectedPrevious = record.Hash;
            expectedSequence++;
        }
        return new ConfigurationVerification(true, records.Count, null, expectedPrevious);
    }

    /// <summary>
    /// Migration 11 (ADR 0007): additive table of saved ARX / output-error runs, same independence rule as the identification studies.
    /// No existing table is modified. Rollback: restore the project database backup; an older MKR refuses user_version 11.
    /// </summary>
    private static void MigrateToVersion11(string path)
    {
        var connectionString = new SqliteConnectionStringBuilder { DataSource = path, Pooling = false, ForeignKeys = true }.ToString();
        using var connection = new SqliteConnection(connectionString);
        connection.Open();
        using var transaction = connection.BeginTransaction();
        using var command = connection.CreateCommand();
        command.Transaction = transaction;
        command.CommandText = "PRAGMA user_version";
        if ((long)command.ExecuteScalar()! != 10)
            return;
        command.CommandText = """
            CREATE TABLE arx_studies (
                id TEXT PRIMARY KEY NOT NULL,
                project_id TEXT NOT NULL REFERENCES projects(id),
                training_id TEXT NOT NULL REFERENCES csv_imports(id),
                validation_id TEXT NOT NULL REFERENCES csv_imports(id),
                created_at TEXT NOT NULL,
                metadata TEXT NOT NULL,
                CHECK(training_id <> validation_id OR (
                    json_extract(metadata, '$.TrainingWindow') IS NOT NULL
                    AND json_extract(metadata, '$.ValidationWindow') IS NOT NULL
                    AND json_extract(metadata, '$.TrainingWindow') <> json_extract(metadata, '$.ValidationWindow')))
            );
            CREATE INDEX arx_studies_project ON arx_studies(project_id, created_at, id);
            PRAGMA user_version = 11;
            """;
        command.ExecuteNonQuery();
        transaction.Commit();
    }

    public IReadOnlyList<ArxStudy> ListArxStudies(Guid projectId)
    {
        using var connection = Open();
        using var command = connection.CreateCommand();
        command.CommandText = "SELECT metadata FROM arx_studies WHERE project_id = $project ORDER BY created_at DESC, id";
        command.Parameters.AddWithValue("$project", projectId.ToString());
        using var reader = command.ExecuteReader();
        var studies = new List<ArxStudy>();
        while (reader.Read())
            studies.Add(JsonSerializer.Deserialize<ArxStudy>(reader.GetString(0)) ?? throw new InvalidDataException("Étude ARX illisible."));
        return studies;
    }

    public void SaveArxStudy(Guid projectId, ArxStudy study)
    {
        using var connection = Open();
        using var command = connection.CreateCommand();
        command.CommandText = """
            INSERT INTO arx_studies (id, project_id, training_id, validation_id, created_at, metadata)
            SELECT $id, $project, $training, $validation, $created, $metadata
            WHERE EXISTS (SELECT 1 FROM csv_imports WHERE id = $training AND project_id = $project)
              AND EXISTS (SELECT 1 FROM csv_imports WHERE id = $validation AND project_id = $project)
            """;
        command.Parameters.AddWithValue("$id", study.Id.ToString());
        command.Parameters.AddWithValue("$project", projectId.ToString());
        command.Parameters.AddWithValue("$training", study.TrainingId.ToString());
        command.Parameters.AddWithValue("$validation", study.ValidationId.ToString());
        command.Parameters.AddWithValue("$created", study.CalculatedAt.ToUniversalTime().ToString("O", CultureInfo.InvariantCulture));
        command.Parameters.AddWithValue("$metadata", JsonSerializer.Serialize(study));
        if (command.ExecuteNonQuery() != 1)
            throw new InvalidDataException("Les deux imports doivent appartenir au projet.");
    }

    public AuditEntry Record(Guid projectId, string actor, string action, string subject, string detail)
    {
        if (projectId == Guid.Empty || string.IsNullOrWhiteSpace(actor) || string.IsNullOrWhiteSpace(action) ||
            actor.Length > 200 || action.Length > 100 || subject.Length > 200 || detail.Length > 4000)
            throw new ArgumentException("Entrée d'audit invalide.");
        using var connection = Open();
        using var transaction = connection.BeginTransaction(deferred: false);   // BEGIN IMMEDIATE: two writers cannot take the same sequence
        using var command = connection.CreateCommand();
        command.Transaction = transaction;
        command.Parameters.AddWithValue("$project", projectId.ToString());
        command.CommandText = "SELECT sequence, hash FROM audit_events WHERE project_id=$project ORDER BY sequence DESC LIMIT 1";
        long sequence = 1;
        var previous = AuditHash.Genesis;
        using (var reader = command.ExecuteReader())
            if (reader.Read())
            {
                sequence = reader.GetInt64(0) + 1;
                previous = reader.GetString(1);
            }
        var at = DateTimeOffset.UtcNow;
        var hash = AuditHash.Compute(projectId, sequence, at, actor, action, subject, detail, previous);
        command.Parameters.Clear();
        command.CommandText = """
            INSERT INTO audit_events (project_id, sequence, at, actor, action, subject, detail, previous_hash, hash)
            SELECT $project, $sequence, $at, $actor, $action, $subject, $detail, $previous, $hash
            WHERE EXISTS (SELECT 1 FROM projects WHERE id = $project)
            """;
        command.Parameters.AddWithValue("$project", projectId.ToString());
        command.Parameters.AddWithValue("$sequence", sequence);
        command.Parameters.AddWithValue("$at", at.UtcDateTime.ToString("O", System.Globalization.CultureInfo.InvariantCulture));
        command.Parameters.AddWithValue("$actor", actor);
        command.Parameters.AddWithValue("$action", action);
        command.Parameters.AddWithValue("$subject", subject);
        command.Parameters.AddWithValue("$detail", detail);
        command.Parameters.AddWithValue("$previous", previous);
        command.Parameters.AddWithValue("$hash", hash);
        if (command.ExecuteNonQuery() != 1)
            throw new InvalidDataException("Projet inconnu : entrée d'audit refusée.");
        transaction.Commit();
        return new AuditEntry(sequence, at, actor, action, subject, detail, previous, hash);
    }

    public IReadOnlyList<AuditEntry> List(Guid projectId)
    {
        using var connection = Open();
        using var command = connection.CreateCommand();
        command.CommandText = "SELECT sequence, at, actor, action, subject, detail, previous_hash, hash FROM audit_events WHERE project_id=$project ORDER BY sequence";
        command.Parameters.AddWithValue("$project", projectId.ToString());
        var entries = new List<AuditEntry>();
        using var reader = command.ExecuteReader();
        while (reader.Read())
            entries.Add(new AuditEntry(reader.GetInt64(0),
                DateTimeOffset.Parse(reader.GetString(1), System.Globalization.CultureInfo.InvariantCulture, System.Globalization.DateTimeStyles.RoundtripKind),
                reader.GetString(2), reader.GetString(3), reader.GetString(4), reader.GetString(5), reader.GetString(6), reader.GetString(7)));
        return entries;
    }

    public AuditVerification Verify(Guid projectId)
    {
        var entries = List(projectId);
        var expectedPrevious = AuditHash.Genesis;
        long expectedSequence = 1;
        foreach (var entry in entries)
        {
            var recomputed = AuditHash.Compute(projectId, entry.Sequence, entry.At, entry.Actor, entry.Action, entry.Subject, entry.Detail, entry.PreviousHash);
            if (entry.Sequence != expectedSequence || entry.PreviousHash != expectedPrevious || entry.Hash != recomputed)
                return new AuditVerification(false, entries.Count, entry.Sequence, entries.Count > 0 ? entries[^1].Hash : AuditHash.Genesis);
            expectedPrevious = entry.Hash;
            expectedSequence++;
        }
        return new AuditVerification(true, entries.Count, null, expectedPrevious);
    }

    public ReviewEvent RecordReview(Guid projectId, Guid runId, ReviewStage stage,
        ReviewState? expected, ReviewState next, string reviewer, string reason, string evidence)
    {
        if (runId == Guid.Empty || !Enum.IsDefined(stage))
            throw new ArgumentException("Étude ou étape invalide.");
        using var connection = Open();
        using var transaction = connection.BeginTransaction(deferred: false);
        using var command = connection.CreateCommand();
        command.Transaction = transaction;
        command.Parameters.AddWithValue("$project", projectId.ToString());
        command.Parameters.AddWithValue("$run", runId.ToString());
        command.Parameters.AddWithValue("$stage", stage.ToString());
        command.CommandText = """
            SELECT state FROM study_reviews WHERE project_id=$project AND run_id=$run AND stage=$stage
            ORDER BY sequence DESC LIMIT 1
            """;
        string? current = command.ExecuteScalar() as string;
        if (current != expected?.ToString())
            throw new InvalidOperationException("La revue a changé. Rechargez son historique.");
        StudyReview.Validate(expected, next, reviewer, reason, evidence);
        var now = DateTimeOffset.UtcNow;
        command.CommandText = """
            INSERT INTO study_reviews(project_id,run_id,stage,state,reviewer,reason,evidence,recorded_at)
            VALUES ($project,$run,$stage,$state,$reviewer,$reason,$evidence,$date)
            """;
        command.Parameters.AddWithValue("$state", next.ToString());
        command.Parameters.AddWithValue("$reviewer", reviewer);
        command.Parameters.AddWithValue("$reason", reason);
        command.Parameters.AddWithValue("$evidence", evidence);
        command.Parameters.AddWithValue("$date", now.ToString("O", CultureInfo.InvariantCulture));
        command.ExecuteNonQuery();
        transaction.Commit();
        return new(projectId, runId, stage, next, reviewer, reason, evidence, now);
    }

    public IReadOnlyList<ReviewEvent> ReadReviewHistory(Guid projectId, Guid runId)
    {
        using var connection = Open();
        using var command = connection.CreateCommand();
        command.CommandText = """
            SELECT stage, state, reviewer, reason, evidence, recorded_at
            FROM study_reviews WHERE project_id=$project AND run_id=$run ORDER BY sequence
            """;
        command.Parameters.AddWithValue("$project", projectId.ToString());
        command.Parameters.AddWithValue("$run", runId.ToString());
        using var rows = command.ExecuteReader();
        var history = new List<ReviewEvent>();
        while (rows.Read())
            history.Add(new(projectId, runId, Enum.Parse<ReviewStage>(rows.GetString(0)),
                Enum.Parse<ReviewState>(rows.GetString(1)), rows.GetString(2), rows.GetString(3),
                rows.GetString(4), DateTimeOffset.ParseExact(rows.GetString(5), "O", CultureInfo.InvariantCulture)));
        return history;
    }

    public IReadOnlyList<Project> List()
    {
        using var connection = Open();
        using var command = connection.CreateCommand();
        command.CommandText = "SELECT id, name, created_at FROM projects ORDER BY created_at, id";
        using var reader = command.ExecuteReader();
        var projects = new List<Project>();
        while (reader.Read())
            projects.Add(new Project(Guid.Parse(reader.GetString(0)), reader.GetString(1),
                DateTimeOffset.ParseExact(reader.GetString(2), "O", CultureInfo.InvariantCulture)));
        return projects;
    }

    public void Add(Project project)
    {
        using var connection = Open();
        using var command = connection.CreateCommand();
        command.CommandText = "INSERT INTO projects (id, name, created_at) VALUES ($id, $name, $created)";
        command.Parameters.AddWithValue("$id", project.Id.ToString());
        command.Parameters.AddWithValue("$name", project.Name);
        command.Parameters.AddWithValue("$created", project.CreatedAt.ToUniversalTime().ToString("O", CultureInfo.InvariantCulture));
        command.ExecuteNonQuery();
    }

    public LoopBrief ReadLoopBrief(Guid projectId)
    {
        using var connection = Open();
        using var command = connection.CreateCommand();
        command.CommandText = "SELECT loop_tag, controlled_quantity, operating_point, control_objective, description FROM projects WHERE id = $project";
        command.Parameters.AddWithValue("$project", projectId.ToString());
        using var reader = command.ExecuteReader();
        if (!reader.Read()) throw new InvalidDataException("Projet introuvable.");
        return new(reader.GetString(0), reader.GetString(1), reader.GetString(2), reader.GetString(3), reader.GetString(4));
    }

    public void SaveLoopBrief(Guid projectId, LoopBrief brief)
    {
        if (brief.Description.Length > 4000)
            throw new ArgumentException("La description est limitée à 4 000 caractères.", nameof(brief));
        using var connection = Open();
        using var command = connection.CreateCommand();
        command.CommandText = """
            UPDATE projects SET loop_tag = $tag, controlled_quantity = $quantity, operating_point = $point,
                control_objective = $objective, description = $description WHERE id = $project
            """;
        command.Parameters.AddWithValue("$project", projectId.ToString());
        command.Parameters.AddWithValue("$tag", brief.Tag);
        command.Parameters.AddWithValue("$quantity", brief.ControlledQuantity);
        command.Parameters.AddWithValue("$point", brief.OperatingPoint);
        command.Parameters.AddWithValue("$objective", brief.Objective);
        command.Parameters.AddWithValue("$description", brief.Description);
        if (command.ExecuteNonQuery() != 1) throw new InvalidDataException("Projet introuvable.");
    }

    public string ReadDescription(Guid projectId)
    {
        using var connection = Open();
        using var command = connection.CreateCommand();
        command.CommandText = "SELECT description FROM projects WHERE id = $project";
        command.Parameters.AddWithValue("$project", projectId.ToString());
        return (string?)command.ExecuteScalar() ?? throw new InvalidDataException("Projet introuvable.");
    }

    public void SaveDescription(Guid projectId, string description)
    {
        if (description.Length > 4000)
            throw new ArgumentException("La description est limitée à 4 000 caractères.", nameof(description));
        using var connection = Open();
        using var command = connection.CreateCommand();
        command.CommandText = "UPDATE projects SET description = $description WHERE id = $project";
        command.Parameters.AddWithValue("$project", projectId.ToString());
        command.Parameters.AddWithValue("$description", description);
        if (command.ExecuteNonQuery() != 1)
            throw new InvalidDataException("Projet introuvable.");
    }

    public IReadOnlyList<ImportSummary> ListImports(Guid projectId)
    {
        using var connection = Open();
        using var command = connection.CreateCommand();
        command.CommandText = """
            SELECT id, file_name, sha256, imported_at FROM csv_imports
            WHERE project_id = $project ORDER BY imported_at DESC, id
            """;
        command.Parameters.AddWithValue("$project", projectId.ToString());
        using var reader = command.ExecuteReader();
        var summaries = new List<ImportSummary>();
        while (reader.Read())
            summaries.Add(ReadSummary(reader));
        return summaries;
    }

    public CsvImport ReadImport(Guid projectId, Guid importId)
    {
        using var connection = Open();
        using var command = connection.CreateCommand();
        command.CommandText = """
            SELECT id, file_name, sha256, imported_at, original, metadata
            FROM csv_imports WHERE project_id = $project AND id = $id
            """;
        command.Parameters.AddWithValue("$project", projectId.ToString());
        command.Parameters.AddWithValue("$id", importId.ToString());
        using var reader = command.ExecuteReader();
        if (!reader.Read())
            throw new InvalidDataException("Import introuvable dans ce projet.");
        var summary = ReadSummary(reader);
        var original = reader.GetFieldValue<byte[]>(4);
        if (Convert.ToHexString(SHA256.HashData(original)) != summary.Sha256)
            throw new InvalidDataException("L’empreinte du fichier original ne correspond pas.");
        var metadata = JsonSerializer.Deserialize<ImportMetadata>(reader.GetString(5))
            ?? throw new InvalidDataException("Métadonnées CSV indisponibles.");
        return new CsvImport(summary, metadata.Delimiter, metadata.Mapping, metadata.Result, metadata.EngineVersion, original, metadata.Acquisition, metadata.Format);
    }

    public void SaveImport(Guid projectId, CsvImport import)
    {
        if (import.Result.Quality is null || Convert.ToHexString(SHA256.HashData(import.Original)) != import.Summary.Sha256)
            throw new InvalidDataException("L’import doit contenir l’original vérifié et son rapport.");
        using var connection = Open();
        using var command = connection.CreateCommand();
        command.CommandText = """
            INSERT INTO csv_imports (id, project_id, file_name, sha256, imported_at, original, metadata)
            VALUES ($id, $project, $file, $sha, $date, $original, $metadata)
            """;
        command.Parameters.AddWithValue("$id", import.Summary.Id.ToString());
        command.Parameters.AddWithValue("$project", projectId.ToString());
        command.Parameters.AddWithValue("$file", import.Summary.FileName);
        command.Parameters.AddWithValue("$sha", import.Summary.Sha256);
        command.Parameters.AddWithValue("$date", import.Summary.ImportedAt.ToUniversalTime().ToString("O", CultureInfo.InvariantCulture));
        command.Parameters.AddWithValue("$original", import.Original);
        command.Parameters.AddWithValue("$metadata",
            JsonSerializer.Serialize(new ImportMetadata(import.Delimiter, import.Mapping, import.Result, import.EngineVersion, import.Acquisition, import.Format)));
        command.ExecuteNonQuery();
    }

    public IReadOnlyList<IdentificationStudy> ListStudies(Guid projectId)
    {
        using var connection = Open();
        using var command = connection.CreateCommand();
        command.CommandText = """
            SELECT metadata FROM identification_studies
            WHERE project_id = $project ORDER BY created_at DESC, id
            """;
        command.Parameters.AddWithValue("$project", projectId.ToString());
        using var reader = command.ExecuteReader();
        var studies = new List<IdentificationStudy>();
        while (reader.Read())
            studies.Add(JsonSerializer.Deserialize<IdentificationStudy>(reader.GetString(0))
                ?? throw new InvalidDataException("Étude d’identification illisible."));
        return studies;
    }

    public void SaveStudy(Guid projectId, IdentificationStudy study)
    {
        using var connection = Open();
        using var command = connection.CreateCommand();
        command.CommandText = """
            INSERT INTO identification_studies (id, project_id, training_id, validation_id, created_at, metadata)
            SELECT $id, $project, $training, $validation, $created, $metadata
            WHERE EXISTS (SELECT 1 FROM csv_imports WHERE id = $training AND project_id = $project)
              AND EXISTS (SELECT 1 FROM csv_imports WHERE id = $validation AND project_id = $project)
            """;
        command.Parameters.AddWithValue("$id", study.Id.ToString());
        command.Parameters.AddWithValue("$project", projectId.ToString());
        command.Parameters.AddWithValue("$training", study.TrainingId.ToString());
        command.Parameters.AddWithValue("$validation", study.ValidationId.ToString());
        command.Parameters.AddWithValue("$created", study.CalculatedAt.ToUniversalTime().ToString("O", CultureInfo.InvariantCulture));
        command.Parameters.AddWithValue("$metadata", JsonSerializer.Serialize(study));
        if (command.ExecuteNonQuery() != 1)
            throw new InvalidDataException("Les deux imports doivent appartenir au projet.");
    }

    public IReadOnlyList<PiStudy> ListPi(Guid projectId, Guid modelId)
    {
        using var connection = Open();
        using var command = connection.CreateCommand();
        command.CommandText = """
            SELECT pi.metadata FROM pi_studies AS pi
            JOIN identification_studies AS fit ON fit.id = pi.model_id
            WHERE fit.project_id = $project AND fit.id = $model
            ORDER BY pi.created_at DESC, pi.id
            """;
        command.Parameters.AddWithValue("$project", projectId.ToString());
        command.Parameters.AddWithValue("$model", modelId.ToString());
        using var reader = command.ExecuteReader();
        var studies = new List<PiStudy>();
        while (reader.Read())
            studies.Add(JsonSerializer.Deserialize<PiStudy>(reader.GetString(0))
                ?? throw new InvalidDataException("Étude PI illisible."));
        return studies;
    }

    public void SavePi(Guid projectId, PiStudy study)
    {
        using var connection = Open();
        using var command = connection.CreateCommand();
        command.CommandText = """
            INSERT INTO pi_studies (id, model_id, created_at, metadata)
            SELECT $id, $model, $created, $metadata
            WHERE EXISTS (SELECT 1 FROM identification_studies WHERE id = $model AND project_id = $project)
            """;
        command.Parameters.AddWithValue("$project", projectId.ToString());
        command.Parameters.AddWithValue("$id", study.Id.ToString());
        command.Parameters.AddWithValue("$model", study.ModelId.ToString());
        command.Parameters.AddWithValue("$created", study.CalculatedAt.ToUniversalTime().ToString("O", CultureInfo.InvariantCulture));
        command.Parameters.AddWithValue("$metadata", JsonSerializer.Serialize(study));
        if (command.ExecuteNonQuery() != 1)
            throw new InvalidDataException("Le modèle doit appartenir au projet.");
    }

    public IReadOnlyList<PiSimulationStudy> ListSimulations(Guid projectId, Guid piId)
    {
        using var connection = Open();
        using var command = connection.CreateCommand();
        command.CommandText = """
            SELECT sim.metadata FROM pi_simulations AS sim
            JOIN pi_studies AS pi ON pi.id = sim.pi_id
            JOIN identification_studies AS fit ON fit.id = pi.model_id
            WHERE fit.project_id = $project AND pi.id = $pi
            ORDER BY sim.created_at DESC, sim.id
            """;
        command.Parameters.AddWithValue("$project", projectId.ToString());
        command.Parameters.AddWithValue("$pi", piId.ToString());
        using var reader = command.ExecuteReader();
        var studies = new List<PiSimulationStudy>();
        while (reader.Read())
            studies.Add(JsonSerializer.Deserialize<PiSimulationStudy>(reader.GetString(0))
                ?? throw new InvalidDataException("Simulation PI illisible."));
        return studies;
    }

    public void SaveSimulation(Guid projectId, PiSimulationStudy study)
    {
        using var connection = Open();
        using var command = connection.CreateCommand();
        command.CommandText = """
            INSERT INTO pi_simulations (id, pi_id, created_at, metadata)
            SELECT $id, $pi, $created, $metadata
            WHERE EXISTS (
                SELECT 1 FROM pi_studies AS pi
                JOIN identification_studies AS fit ON fit.id = pi.model_id
                WHERE pi.id = $pi AND fit.project_id = $project
            )
            """;
        command.Parameters.AddWithValue("$project", projectId.ToString());
        command.Parameters.AddWithValue("$id", study.Id.ToString());
        command.Parameters.AddWithValue("$pi", study.PiId.ToString());
        command.Parameters.AddWithValue("$created", study.CalculatedAt.ToUniversalTime().ToString("O", CultureInfo.InvariantCulture));
        command.Parameters.AddWithValue("$metadata", JsonSerializer.Serialize(study));
        if (command.ExecuteNonQuery() != 1)
            throw new InvalidDataException("Le calcul PI doit appartenir au projet.");
    }

    private static ImportSummary ReadSummary(SqliteDataReader reader) =>
        new(Guid.Parse(reader.GetString(0)), reader.GetString(1), reader.GetString(2),
            DateTimeOffset.ParseExact(reader.GetString(3), "O", CultureInfo.InvariantCulture));

    private sealed record ImportMetadata(string Delimiter, CsvMapping Mapping, CsvResult Result, string EngineVersion, AcquisitionOrigin? Acquisition = null, CsvFormat? Format = null);

    private SqliteConnection Open()
    {
        var connection = new SqliteConnection(_connectionString);
        try
        {
            connection.Open();
            return connection;
        }
        catch
        {
            connection.Dispose();
            throw;
        }
    }
}
