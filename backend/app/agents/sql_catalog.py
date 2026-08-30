"""Business schema prompt context for the EnergyOps-AI SQL agent."""

SQL_SCHEMA_CONTEXT = """
Base PostgreSQL EnergyOps-AI.

Tables et relations:
- stations(station_id PK, station_name, brand, city, department, region, status, latitude,
  longitude, opened_at)
- terminals(terminal_id PK, station_id FK -> stations, software_version, status, last_seen)
- pumps(pump_id PK, station_id FK -> stations, pump_number, fuel_type, status)
- transactions(transaction_id PK, station_id FK -> stations, terminal_id FK -> terminals,
  timestamp, amount, payment_scheme, response_code, status)
- fuel_sales(sale_id PK, transaction_id FK -> transactions nullable, station_id FK -> stations,
  pump_id FK -> pumps, timestamp, fuel_type, liters, gross_amount, payment_scheme, sale_status)
- response_codes(response_code PK, label, severity, support_action)
- incidents(incident_id PK, station_id FK -> stations, terminal_id FK -> terminals nullable,
  severity, category, title, root_cause, opened_at, resolved_at, status)
- support_tickets(ticket_id PK, incident_id FK -> incidents nullable, station_id FK -> stations,
  priority, queue, sla_target_hours, opened_at, closed_at, status)
- technician_interventions(intervention_id PK, ticket_id FK -> support_tickets,
  station_id FK -> stations, technician_team, intervention_type, started_at, ended_at, outcome)
- site_health(station_id PK/FK -> stations, heartbeat_at, connectivity_status)
- network_events(event_id PK, station_id FK -> stations, terminal_id FK -> terminals nullable,
  event_type, severity, started_at, ended_at, packet_loss_pct, latency_ms)
- deployments(deployment_id PK, station_id FK -> stations, application_version, deployment_date)
- settlement_batches(batch_id PK, station_id FK -> stations, terminal_id FK -> terminals,
  opened_at, closed_at, transaction_count, total_amount, settlement_status, retry_count)
- alerts(alert_id PK, station_id FK -> stations, terminal_id FK -> terminals nullable,
  alert_type, severity, message, created_at, acknowledged)

Regles metier:
- Les stations sont des sites TotalEnergies en France.
- Les transactions status='declined' representent les paiements refuses.
- Le response_code '00' represente un paiement approuve.
- Les incidents ouverts ont status different de 'resolved'.
- Les heartbeats vieux de plus de 15 minutes ou connectivity_status different de 'online'
  signalent des sites a investiguer.
- Les batches settlement non regles ont settlement_status different de 'settled'.
- Un ticket support est en retard si closed_at est nul et opened_at + sla_target_hours est
  inferieur a NOW().

Exemples de questions:
- nombre d'incidents par station en France
- taux de refus par schema de paiement ou par region
- ventes carburant en litres par region, station ou type de carburant
- tickets support hors SLA par priorite et par file
- interventions techniciennes ouvertes par region
- stations sans heartbeat recent
- erreurs RC-91 ou RC-96 par terminal
"""
