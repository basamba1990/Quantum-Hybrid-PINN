BEGIN IMMEDIATE;

CREATE TABLE trace_executions (
    execution_id TEXT PRIMARY KEY,
    request_id TEXT NOT NULL UNIQUE,
    request_sha256 TEXT NOT NULL,
    request_json TEXT NOT NULL,
    trace_id TEXT NOT NULL,
    model_id TEXT NOT NULL,
    model_version TEXT,
    consumed_input_json TEXT NOT NULL,
    consumed_parameters_json TEXT NOT NULL,
    consumed_input_sha256 TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('RUNNING', 'COMPLETED', 'FAILED', 'INTERRUPTED')),
    result_json TEXT,
    result_sha256 TEXT,
    response_json TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    completed_at TEXT
);

CREATE INDEX trace_executions_trace_id_idx ON trace_executions(trace_id, created_at);
PRAGMA user_version = 1;

COMMIT;
