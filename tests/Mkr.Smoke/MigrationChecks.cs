using Microsoft.Data.Sqlite;
using Mkr.Core;
using Mkr.Infrastructure;

/// <summary>
/// LOT 1 (audit 2026-12-05, point 2): project databases written by every historical schema generation v8–v12 must open, migrate
/// to <see cref="SqliteProjectStore.CurrentSchemaVersion"/>, keep every row, and leave a backup that still holds the original schema.
/// v8 is built from the historical DDL (migrations 1–8) with data in every table of that generation. v9–v12 are derived from the
/// migrated database by removing exactly the tables later migrations added (migrations 10, 11 and 12 are purely additive) and
/// restoring the version number; the v9 rebuild of identification_studies is therefore exercised from the real v8 fixture.
/// </summary>
internal static class MigrationChecks
{
    private static readonly string[] DataTables = ["projects", "csv_imports", "identification_studies", "pi_studies", "pi_simulations", "study_reviews"];

    internal static void Run(DirectoryInfo directory, Action<bool, string> require)
    {
        var root = directory.CreateSubdirectory("migrations");
        var v8 = Path.Combine(root.FullName, "v8.db");
        BuildSchemaV8(v8);
        var expected = Counts(v8);
        require(DataTables.All(table => expected[table] >= 1), "The v8 fixture holds rows in every table of its generation.");

        // v8 → current, through migrations 9, 10, 11 and 12.
        new SqliteProjectStore(v8);
        AssertMigrated(v8, 8, expected, require);
        var tables = TableNames(v8);
        require(tables.IsSupersetOf(["audit_events", "arx_studies", "configuration_versions", "trial_events"]), "Migrating v8 creates the audit, ARX, configuration-history and trial-event tables.");
        require(ReadScalar(v8, "SELECT sql FROM sqlite_master WHERE name = 'identification_studies'").Contains("TrainingWindow", StringComparison.Ordinal),
            "Migration 9 rebuilt identification_studies with the window-aware CHECK.");

        // v9, v10, v11, v12: remove what the later migrations added, restore the version, reopen.
        foreach (var (version, dropped) in new (int, string[])[]
                 {
                     (9, ["audit_events", "arx_studies", "configuration_versions", "trial_events"]),
                     (10, ["arx_studies", "configuration_versions", "trial_events"]),
                     (11, ["configuration_versions", "trial_events"]),
                     (12, ["trial_events"])
                 })
        {
            var path = Path.Combine(root.FullName, $"v{version}.db");
            File.Copy(v8, path, true);
            using (var connection = Open(path))
            {
                using var command = connection.CreateCommand();
                command.CommandText = string.Concat(dropped.Select(table => $"DROP TABLE {table};")) + $"PRAGMA user_version = {version};";
                command.ExecuteNonQuery();
            }
            require(Version(path) == version, $"The v{version} fixture carries user_version {version}.");
            new SqliteProjectStore(path);
            AssertMigrated(path, version, expected, require);
            require(TableNames(path).IsSupersetOf(dropped), $"Migrating v{version} recreates {string.Join(", ", dropped)}.");
        }

        // The audit log of the migrated v9 database is append-only (migration 10 triggers).
        var audit = Path.Combine(root.FullName, "v9.db");
        using (var connection = Open(audit))
        {
            using var command = connection.CreateCommand();
            command.CommandText = "SELECT COUNT(*) FROM sqlite_master WHERE type = 'trigger' AND name LIKE 'audit_events_no_%'";
            require((long)command.ExecuteScalar()! == 2, "The migrated audit log keeps its append-only triggers.");
        }

        // ADR 0014: a trial session interrupted (application closed) and reopened keeps its journal, and the journal refuses edits and deletions.
        var journalPath = Path.Combine(root.FullName, "v12.db");
        var project = Guid.Parse("00000000-0000-0000-0000-000000000001");
        var session = Guid.Parse("00000000-0000-0000-0000-0000000000e1");
        var at = new DateTimeOffset(2026, 12, 5, 10, 0, 0, TimeSpan.Zero);
        var log = (ITrialEventLog)new SqliteProjectStore(journalPath);
        log.Record(project, session, TrialEventKinds.SessionStarted, at, "{}");
        log.Record(project, session, TrialEventKinds.StepDetected, at.AddSeconds(30), "{\"amplitude\":2.5}");
        var reopened = (ITrialEventLog)new SqliteProjectStore(journalPath);
        require(reopened.ListEvents(session).Count == 2 && reopened.VerifyEvents(session).Intact, "A reopened project database keeps the trial journal of an interrupted session, intact.");
        reopened.Record(project, session, TrialEventKinds.Interrupted, at.AddSeconds(31), "{\"lastSample\":30}");
        reopened.Record(project, session, TrialEventKinds.Resumed, at.AddSeconds(90), "{\"fromSample\":31}");
        require(reopened.ListEvents(session).Count == 4 && reopened.VerifyEvents(session).Intact && reopened.Sessions(project).SequenceEqual([session]),
            "Resuming appends to the same session, with a contiguous sequence and an intact chain.");
        bool refusedEdit = false, refusedDelete = false, refusedOrder = false;
        using (var connection = Open(journalPath))
        {
            using var command = connection.CreateCommand();
            command.CommandText = "UPDATE trial_events SET detail = '{}'";
            try { command.ExecuteNonQuery(); } catch (SqliteException) { refusedEdit = true; }
            command.CommandText = "DELETE FROM trial_events";
            try { command.ExecuteNonQuery(); } catch (SqliteException) { refusedDelete = true; }
        }
        try { reopened.Record(project, session, TrialEventKinds.SessionStarted, at, "{}"); } catch (InvalidOperationException) { refusedOrder = true; }
        require(refusedEdit && refusedDelete, "The trial journal refuses UPDATE and DELETE (triggers).");
        require(refusedOrder, "The journal refuses an event that breaks the session lifecycle.");

        // A database from the future is refused, not misread.
        var future = Path.Combine(root.FullName, "future.db");
        File.Copy(v8, future, true);
        using (var connection = Open(future))
        {
            using var command = connection.CreateCommand();
            command.CommandText = $"PRAGMA user_version = {SqliteProjectStore.CurrentSchemaVersion + 1}";
            command.ExecuteNonQuery();
        }
        bool refused = false;
        try { new SqliteProjectStore(future); } catch (InvalidDataException) { refused = true; }
        require(refused, "A database newer than this build is refused (InvalidDataException).");
    }

    private static void AssertMigrated(string path, int from, Dictionary<string, long> expected, Action<bool, string> require)
    {
        require(Version(path) == SqliteProjectStore.CurrentSchemaVersion, $"Migration from v{from} reaches the current schema version.");
        var after = Counts(path);
        foreach (var table in DataTables)
            require(after[table] == expected[table], $"Migration from v{from} keeps every row of {table} ({expected[table]}).");
        using (var connection = Open(path))
        {
            using var command = connection.CreateCommand();
            command.CommandText = "PRAGMA foreign_key_check";
            using var reader = command.ExecuteReader();
            require(!reader.Read(), $"Migration from v{from} leaves no orphan reference.");
        }
        var backups = new DirectoryInfo(Path.GetDirectoryName(path)!).GetFiles($"{Path.GetFileName(path)}.backup-v{from}-*");
        require(backups.Length == 1, $"Migration from v{from} made exactly one backup.");
        require(Version(backups[0].FullName) == from, $"The v{from} backup keeps its original schema version.");
        var backupCounts = Counts(backups[0].FullName);
        foreach (var table in DataTables)
            require(backupCounts[table] == expected[table], $"The v{from} backup keeps the original rows of {table}.");
    }

    private static void BuildSchemaV8(string path)
    {
        using var connection = Open(path);
        using var command = connection.CreateCommand();
        command.CommandText = """
            CREATE TABLE projects (id TEXT PRIMARY KEY NOT NULL, name TEXT NOT NULL, created_at TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '', loop_tag TEXT NOT NULL DEFAULT '', controlled_quantity TEXT NOT NULL DEFAULT '',
                operating_point TEXT NOT NULL DEFAULT '', control_objective TEXT NOT NULL DEFAULT '');
            CREATE TABLE csv_imports (id TEXT PRIMARY KEY NOT NULL, project_id TEXT NOT NULL REFERENCES projects(id), file_name TEXT NOT NULL,
                sha256 TEXT NOT NULL, imported_at TEXT NOT NULL, original BLOB NOT NULL, metadata TEXT NOT NULL);
            CREATE INDEX csv_imports_project ON csv_imports(project_id, imported_at, id);
            CREATE TABLE identification_studies (id TEXT PRIMARY KEY NOT NULL, project_id TEXT NOT NULL REFERENCES projects(id),
                training_id TEXT NOT NULL REFERENCES csv_imports(id), validation_id TEXT NOT NULL REFERENCES csv_imports(id),
                created_at TEXT NOT NULL, metadata TEXT NOT NULL, CHECK(training_id <> validation_id));
            CREATE INDEX identification_studies_project ON identification_studies(project_id, created_at, id);
            CREATE TABLE pi_studies (id TEXT PRIMARY KEY NOT NULL, model_id TEXT NOT NULL REFERENCES identification_studies(id),
                created_at TEXT NOT NULL, metadata TEXT NOT NULL);
            CREATE INDEX pi_studies_model ON pi_studies(model_id, created_at, id);
            CREATE TABLE pi_simulations (id TEXT PRIMARY KEY NOT NULL, pi_id TEXT NOT NULL REFERENCES pi_studies(id),
                created_at TEXT NOT NULL, metadata TEXT NOT NULL);
            CREATE INDEX pi_simulations_pi ON pi_simulations(pi_id, created_at, id);
            CREATE TABLE study_reviews (sequence INTEGER PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id),
                run_id TEXT NOT NULL, stage TEXT NOT NULL, state TEXT NOT NULL, reviewer TEXT NOT NULL, reason TEXT NOT NULL,
                evidence TEXT NOT NULL, recorded_at TEXT NOT NULL);
            CREATE INDEX study_review_history ON study_reviews(project_id, run_id, stage, sequence);
            INSERT INTO projects VALUES ('00000000-0000-0000-0000-000000000001', 'Boucle PIC-101', '2025-06-01T08:00:00.0000000+00:00',
                'Procédé d’essai', 'PIC-101', 'Pression', '4 bar', 'Tenir la pression aval');
            INSERT INTO csv_imports VALUES ('00000000-0000-0000-0000-0000000000a1', '00000000-0000-0000-0000-000000000001', 'essai-1.csv', 'aa', '2025-06-01T08:05:00.0000000+00:00', x'74', '{}');
            INSERT INTO csv_imports VALUES ('00000000-0000-0000-0000-0000000000a2', '00000000-0000-0000-0000-000000000001', 'essai-2.csv', 'bb', '2025-06-01T08:06:00.0000000+00:00', x'75', '{}');
            INSERT INTO identification_studies VALUES ('00000000-0000-0000-0000-0000000000b1', '00000000-0000-0000-0000-000000000001',
                '00000000-0000-0000-0000-0000000000a1', '00000000-0000-0000-0000-0000000000a2', '2025-06-01T09:00:00.0000000+00:00', '{"Model":"FOPDT"}');
            INSERT INTO pi_studies VALUES ('00000000-0000-0000-0000-0000000000c1', '00000000-0000-0000-0000-0000000000b1', '2025-06-01T09:10:00.0000000+00:00', '{"Kp":1.2}');
            INSERT INTO pi_simulations VALUES ('00000000-0000-0000-0000-0000000000d1', '00000000-0000-0000-0000-0000000000c1', '2025-06-01T09:20:00.0000000+00:00', '{}');
            INSERT INTO study_reviews (project_id, run_id, stage, state, reviewer, reason, evidence, recorded_at)
                VALUES ('00000000-0000-0000-0000-000000000001', 'r1', 'validation', 'accepted', 'ingénieur', 'essai indépendant', '{}', '2025-06-01T09:30:00.0000000+00:00');
            PRAGMA user_version = 8;
            """;
        command.ExecuteNonQuery();
    }

    private static SqliteConnection Open(string path)
    {
        var connection = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = path, Pooling = false }.ToString());
        connection.Open();
        return connection;
    }

    private static long Version(string path) => long.Parse(ReadScalar(path, "PRAGMA user_version"), System.Globalization.CultureInfo.InvariantCulture);

    private static string ReadScalar(string path, string sql)
    {
        using var connection = Open(path);
        using var command = connection.CreateCommand();
        command.CommandText = sql;
        return Convert.ToString(command.ExecuteScalar(), System.Globalization.CultureInfo.InvariantCulture) ?? "";
    }

    private static HashSet<string> TableNames(string path)
    {
        using var connection = Open(path);
        using var command = connection.CreateCommand();
        command.CommandText = "SELECT name FROM sqlite_master WHERE type = 'table'";
        using var reader = command.ExecuteReader();
        var names = new HashSet<string>();
        while (reader.Read()) names.Add(reader.GetString(0));
        return names;
    }

    private static Dictionary<string, long> Counts(string path)
    {
        using var connection = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = path, Pooling = false, Mode = SqliteOpenMode.ReadOnly }.ToString());
        connection.Open();
        var counts = new Dictionary<string, long>();
        foreach (var table in DataTables)
        {
            using var command = connection.CreateCommand();
            command.CommandText = $"SELECT COUNT(*) FROM {table}";
            counts[table] = (long)command.ExecuteScalar()!;
        }
        return counts;
    }
}
