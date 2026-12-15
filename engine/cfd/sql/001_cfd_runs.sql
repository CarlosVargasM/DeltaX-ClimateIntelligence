PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS cfd_runs (
    run_id TEXT PRIMARY KEY,
    created_utc TEXT NOT NULL,
    scenario_id TEXT NOT NULL,
    scenario_kind TEXT NOT NULL CHECK(scenario_kind IN ('controlled','territorial_input')),
    source_revision TEXT NOT NULL,
    simulated_seconds REAL NOT NULL CHECK(simulated_seconds>0),
    numerical_acceptance INTEGER NOT NULL CHECK(numerical_acceptance IN (0,1)),
    configuration_json TEXT NOT NULL,
    diagnostics_json TEXT NOT NULL,
    CHECK(length(run_id)=36)
);
CREATE TABLE IF NOT EXISTS cfd_run_assets (
    run_id TEXT NOT NULL REFERENCES cfd_runs(run_id) ON DELETE CASCADE,
    relative_path TEXT NOT NULL,
    sha256 TEXT NOT NULL CHECK(length(sha256)=64),
    bytes INTEGER NOT NULL CHECK(bytes>=0),
    PRIMARY KEY(run_id,relative_path)
);
