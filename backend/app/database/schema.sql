CREATE TABLE IF NOT EXISTS stations (
    station_id INTEGER PRIMARY KEY,
    station_name TEXT NOT NULL,
    region TEXT NOT NULL,
    status TEXT NOT NULL,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL
);

CREATE TABLE IF NOT EXISTS terminals (
    terminal_id INTEGER PRIMARY KEY,
    station_id INTEGER NOT NULL REFERENCES stations(station_id),
    software_version TEXT NOT NULL,
    status TEXT NOT NULL,
    last_seen TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS transactions (
    transaction_id BIGINT PRIMARY KEY,
    station_id INTEGER NOT NULL REFERENCES stations(station_id),
    terminal_id INTEGER NOT NULL REFERENCES terminals(terminal_id),
    timestamp TIMESTAMP NOT NULL,
    amount NUMERIC(10, 2) NOT NULL,
    payment_scheme TEXT NOT NULL,
    response_code TEXT NOT NULL,
    status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS incidents (
    incident_id BIGINT PRIMARY KEY,
    station_id INTEGER NOT NULL REFERENCES stations(station_id),
    severity TEXT NOT NULL,
    category TEXT NOT NULL,
    opened_at TIMESTAMP NOT NULL,
    resolved_at TIMESTAMP NULL,
    status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS site_health (
    station_id INTEGER PRIMARY KEY REFERENCES stations(station_id),
    heartbeat_at TIMESTAMP NOT NULL,
    connectivity_status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS deployments (
    deployment_id BIGINT PRIMARY KEY,
    station_id INTEGER NOT NULL REFERENCES stations(station_id),
    application_version TEXT NOT NULL,
    deployment_date DATE NOT NULL
);

