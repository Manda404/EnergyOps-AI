CREATE TABLE IF NOT EXISTS stations (
    station_id INTEGER PRIMARY KEY,
    station_name TEXT NOT NULL,
    brand TEXT NOT NULL DEFAULT 'TotalEnergies',
    city TEXT NOT NULL DEFAULT 'Unknown',
    department TEXT NOT NULL DEFAULT 'Unknown',
    region TEXT NOT NULL,
    status TEXT NOT NULL,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    opened_at DATE NULL
);

CREATE TABLE IF NOT EXISTS response_codes (
    response_code TEXT PRIMARY KEY,
    label TEXT NOT NULL,
    severity TEXT NOT NULL,
    support_action TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS terminals (
    terminal_id INTEGER PRIMARY KEY,
    station_id INTEGER NOT NULL REFERENCES stations(station_id),
    software_version TEXT NOT NULL,
    status TEXT NOT NULL,
    last_seen TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS pumps (
    pump_id INTEGER PRIMARY KEY,
    station_id INTEGER NOT NULL REFERENCES stations(station_id),
    pump_number INTEGER NOT NULL,
    fuel_type TEXT NOT NULL,
    status TEXT NOT NULL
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

CREATE TABLE IF NOT EXISTS fuel_sales (
    sale_id BIGINT PRIMARY KEY,
    transaction_id BIGINT NULL REFERENCES transactions(transaction_id),
    station_id INTEGER NOT NULL REFERENCES stations(station_id),
    pump_id INTEGER NOT NULL REFERENCES pumps(pump_id),
    timestamp TIMESTAMP NOT NULL,
    fuel_type TEXT NOT NULL,
    liters NUMERIC(10, 2) NOT NULL,
    gross_amount NUMERIC(10, 2) NOT NULL,
    payment_scheme TEXT NOT NULL,
    sale_status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS incidents (
    incident_id BIGINT PRIMARY KEY,
    station_id INTEGER NOT NULL REFERENCES stations(station_id),
    terminal_id INTEGER NULL REFERENCES terminals(terminal_id),
    severity TEXT NOT NULL,
    category TEXT NOT NULL,
    title TEXT NOT NULL DEFAULT 'Operational incident',
    root_cause TEXT NULL,
    opened_at TIMESTAMP NOT NULL,
    resolved_at TIMESTAMP NULL,
    status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS support_tickets (
    ticket_id BIGINT PRIMARY KEY,
    incident_id BIGINT NULL REFERENCES incidents(incident_id),
    station_id INTEGER NOT NULL REFERENCES stations(station_id),
    priority TEXT NOT NULL,
    queue TEXT NOT NULL,
    sla_target_hours INTEGER NOT NULL,
    opened_at TIMESTAMP NOT NULL,
    closed_at TIMESTAMP NULL,
    status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS technician_interventions (
    intervention_id BIGINT PRIMARY KEY,
    ticket_id BIGINT NOT NULL REFERENCES support_tickets(ticket_id),
    station_id INTEGER NOT NULL REFERENCES stations(station_id),
    technician_team TEXT NOT NULL,
    intervention_type TEXT NOT NULL,
    started_at TIMESTAMP NOT NULL,
    ended_at TIMESTAMP NULL,
    outcome TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS site_health (
    station_id INTEGER PRIMARY KEY REFERENCES stations(station_id),
    heartbeat_at TIMESTAMP NOT NULL,
    connectivity_status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS network_events (
    event_id BIGINT PRIMARY KEY,
    station_id INTEGER NOT NULL REFERENCES stations(station_id),
    terminal_id INTEGER NULL REFERENCES terminals(terminal_id),
    event_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    started_at TIMESTAMP NOT NULL,
    ended_at TIMESTAMP NULL,
    packet_loss_pct NUMERIC(5, 2) NOT NULL,
    latency_ms INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS deployments (
    deployment_id BIGINT PRIMARY KEY,
    station_id INTEGER NOT NULL REFERENCES stations(station_id),
    application_version TEXT NOT NULL,
    deployment_date DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS settlement_batches (
    batch_id BIGINT PRIMARY KEY,
    station_id INTEGER NOT NULL REFERENCES stations(station_id),
    terminal_id INTEGER NOT NULL REFERENCES terminals(terminal_id),
    opened_at TIMESTAMP NOT NULL,
    closed_at TIMESTAMP NULL,
    transaction_count INTEGER NOT NULL,
    total_amount NUMERIC(12, 2) NOT NULL,
    settlement_status TEXT NOT NULL,
    retry_count INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS alerts (
    alert_id BIGINT PRIMARY KEY,
    station_id INTEGER NOT NULL REFERENCES stations(station_id),
    terminal_id INTEGER NULL REFERENCES terminals(terminal_id),
    alert_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL,
    acknowledged BOOLEAN NOT NULL DEFAULT FALSE
);
