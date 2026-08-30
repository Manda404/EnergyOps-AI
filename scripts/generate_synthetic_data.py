"""Generate realistic relational mock data for the EnergyOps-AI platform."""

from __future__ import annotations

import csv
import random
from datetime import UTC, datetime, timedelta
from pathlib import Path

random.seed(42)

FRENCH_SITES = [
    ("Paris Porte de Saint-Cloud", "Paris", "75", "Ile-de-France", 48.838, 2.253),
    ("Paris La Defense", "Courbevoie", "92", "Ile-de-France", 48.895, 2.238),
    ("Lille Europe", "Lille", "59", "Hauts-de-France", 50.638, 3.075),
    ("A1 Ressons", "Ressons-sur-Matz", "60", "Hauts-de-France", 49.537, 2.744),
    ("Rouen Rive Gauche", "Rouen", "76", "Normandie", 49.432, 1.083),
    ("Rennes Alma", "Rennes", "35", "Bretagne", 48.083, -1.681),
    ("Nantes Atlantis", "Saint-Herblain", "44", "Pays de la Loire", 47.223, -1.631),
    ("Bordeaux Lac", "Bordeaux", "33", "Nouvelle-Aquitaine", 44.878, -0.568),
    ("Toulouse Blagnac", "Blagnac", "31", "Occitanie", 43.637, 1.389),
    ("Montpellier Sud", "Montpellier", "34", "Occitanie", 43.582, 3.905),
    ("Marseille Prado", "Marseille", "13", "Provence-Alpes-Cote d'Azur", 43.267, 5.386),
    ("Nice Arenas", "Nice", "06", "Provence-Alpes-Cote d'Azur", 43.669, 7.216),
    ("Lyon Part-Dieu", "Lyon", "69", "Auvergne-Rhone-Alpes", 45.76, 4.859),
    ("A6 Macon", "Macon", "71", "Bourgogne-Franche-Comte", 46.306, 4.833),
    ("Grenoble Echirolles", "Echirolles", "38", "Auvergne-Rhone-Alpes", 45.143, 5.718),
    ("Clermont La Pardieu", "Clermont-Ferrand", "63", "Auvergne-Rhone-Alpes", 45.76, 3.139),
    ("Dijon Toison d'Or", "Dijon", "21", "Bourgogne-Franche-Comte", 47.351, 5.041),
    ("Strasbourg Port du Rhin", "Strasbourg", "67", "Grand Est", 48.57, 7.79),
    ("Metz Technopole", "Metz", "57", "Grand Est", 49.095, 6.228),
    ("Nancy Sud", "Houdemont", "54", "Grand Est", 48.644, 6.185),
    ("Tours Nord", "Tours", "37", "Centre-Val de Loire", 47.428, 0.704),
    ("Orleans Saran", "Saran", "45", "Centre-Val de Loire", 47.951, 1.875),
    ("Brest Port", "Brest", "29", "Bretagne", 48.39, -4.486),
    ("Le Mans Universite", "Le Mans", "72", "Pays de la Loire", 48.019, 0.161),
    ("Reims Tinqueux", "Tinqueux", "51", "Grand Est", 49.25, 3.991),
    ("A7 Valence", "Valence", "26", "Auvergne-Rhone-Alpes", 44.933, 4.892),
    ("Avignon Courtine", "Avignon", "84", "Provence-Alpes-Cote d'Azur", 43.926, 4.805),
    ("Bayonne Ametzondo", "Bayonne", "64", "Nouvelle-Aquitaine", 43.491, -1.474),
    ("A10 Poitiers", "Poitiers", "86", "Nouvelle-Aquitaine", 46.581, 0.34),
    ("Caen Mondeville", "Mondeville", "14", "Normandie", 49.174, -0.322),
    ("A9 Perpignan", "Perpignan", "66", "Occitanie", 42.688, 2.895),
    ("A43 Chambery", "Chambery", "73", "Auvergne-Rhone-Alpes", 45.572, 5.919),
    ("Mulhouse Sausheim", "Sausheim", "68", "Grand Est", 47.789, 7.373),
    ("A1 Arras", "Arras", "62", "Hauts-de-France", 50.292, 2.777),
    ("La Rochelle Beaulieu", "Puilboreau", "17", "Nouvelle-Aquitaine", 46.187, -1.117),
    ("Saint-Etienne Monthieu", "Saint-Etienne", "42", "Auvergne-Rhone-Alpes", 45.436, 4.414),
    ("Toulon La Garde", "La Garde", "83", "Provence-Alpes-Cote d'Azur", 43.124, 6.01),
    ("A11 Chartres", "Chartres", "28", "Centre-Val de Loire", 48.456, 1.489),
    ("A13 Mantes", "Mantes-la-Ville", "78", "Ile-de-France", 48.974, 1.717),
    ("A4 Meaux", "Meaux", "77", "Ile-de-France", 48.957, 2.878),
]

SCHEMES = ["Visa", "Mastercard", "Amex", "Fleet Card", "GR Card"]
FUEL_TYPES = ["SP95-E10", "SP98", "Diesel", "Excellium Diesel", "AdBlue"]
FUEL_PRICE_PER_LITER = {
    "SP95-E10": 1.83,
    "SP98": 1.92,
    "Diesel": 1.76,
    "Excellium Diesel": 1.88,
    "AdBlue": 0.92,
}
APP_VERSIONS = ["2026.06.3", "2026.07.1", "2026.08.0", "2026.08.2"]
RESPONSE_CODES = {
    "00": ("Approved", "info", "No action required."),
    "RC-05": ("Do not honor", "medium", "Retry once, then ask for another payment method."),
    "RC-51": ("Insufficient funds", "low", "Explain issuer refusal and check card balance."),
    "RC-91": ("Issuer or switch unavailable", "high", "Check gateway reachability."),
    "RC-96": ("System malfunction", "critical", "Escalate to L2 and inspect logs."),
    "RC-12": ("Invalid transaction", "medium", "Verify terminal configuration."),
}


def main() -> None:
    """Generate every CSV table used by the local PostgreSQL dataset."""
    out = Path("data/synthetic")
    out.mkdir(parents=True, exist_ok=True)
    now = datetime.now(UTC).replace(tzinfo=None)

    stations = build_stations(now)
    terminals = build_terminals(stations, now)
    pumps = build_pumps(stations)
    transactions = build_transactions(terminals, now)
    fuel_sales = build_fuel_sales(transactions, pumps, now)
    incidents = build_incidents(stations, terminals, transactions, now)
    tickets = build_support_tickets(incidents, stations, now)
    interventions = build_technician_interventions(tickets, now)
    health = build_site_health(stations, incidents, now)
    network_events = build_network_events(stations, terminals, now)
    deployments = build_deployments(stations, now)
    batches = build_settlement_batches(terminals, transactions, now)
    alerts = build_alerts(incidents, network_events)

    write_csv(out / "stations.csv", stations)
    write_csv(out / "response_codes.csv", build_response_codes())
    write_csv(out / "terminals.csv", terminals)
    write_csv(out / "pumps.csv", pumps)
    write_csv(out / "transactions.csv", transactions)
    write_csv(out / "fuel_sales.csv", fuel_sales)
    write_csv(out / "incidents.csv", incidents)
    write_csv(out / "support_tickets.csv", tickets)
    write_csv(out / "technician_interventions.csv", interventions)
    write_csv(out / "site_health.csv", health)
    write_csv(out / "network_events.csv", network_events)
    write_csv(out / "deployments.csv", deployments)
    write_csv(out / "settlement_batches.csv", batches)
    write_csv(out / "alerts.csv", alerts)


def build_stations(now: datetime) -> list[dict]:
    """Build French TotalEnergies station records with operational statuses."""
    rows = []
    for station_id, site in enumerate(FRENCH_SITES, start=4001):
        name, city, department, region, lat, lon = site
        rows.append(
            {
                "station_id": station_id,
                "station_name": f"TotalEnergies {name}",
                "brand": "TotalEnergies",
                "city": city,
                "department": department,
                "region": region,
                "status": random.choices(
                    ["active", "maintenance", "degraded"],
                    [0.78, 0.08, 0.14],
                )[0],
                "latitude": round(lat + random.uniform(-0.015, 0.015), 6),
                "longitude": round(lon + random.uniform(-0.015, 0.015), 6),
                "opened_at": (now - timedelta(days=random.randint(600, 6000))).date(),
            }
        )
    return rows


def build_response_codes() -> list[dict]:
    """Build payment response-code reference data."""
    return [
        {"response_code": code, "label": label, "severity": severity, "support_action": action}
        for code, (label, severity, action) in RESPONSE_CODES.items()
    ]


def build_terminals(stations: list[dict], now: datetime) -> list[dict]:
    """Build payment terminals attached to each station."""
    rows = []
    for station in stations:
        for offset in range(1, random.randint(3, 6)):
            is_problem_site = station["status"] in {"maintenance", "degraded"}
            status = random.choices(
                ["online", "offline", "degraded"],
                [0.84, 0.10 if is_problem_site else 0.03, 0.06 if is_problem_site else 0.03],
            )[0]
            rows.append(
                {
                    "terminal_id": station["station_id"] * 10 + offset,
                    "station_id": station["station_id"],
                    "software_version": random.choices(APP_VERSIONS, [0.08, 0.22, 0.35, 0.35])[0],
                    "status": status,
                    "last_seen": now
                    - timedelta(minutes=random.randint(0, 140 if status != "online" else 25)),
                }
            )
    return rows


def build_pumps(stations: list[dict]) -> list[dict]:
    """Build fuel pumps attached to each station."""
    rows = []
    for station in stations:
        for pump_number in range(1, random.randint(5, 10)):
            rows.append(
                {
                    "pump_id": station["station_id"] * 100 + pump_number,
                    "station_id": station["station_id"],
                    "pump_number": pump_number,
                    "fuel_type": random.choice(FUEL_TYPES),
                    "status": random.choices(
                        ["available", "unavailable", "maintenance"],
                        [0.86, 0.08, 0.06],
                    )[0],
                }
            )
    return rows


def build_transactions(terminals: list[dict], now: datetime) -> list[dict]:
    """Build payment transactions with realistic approval and decline patterns."""
    rows = []
    tx_id = 1
    for terminal in terminals:
        volume = random.randint(35, 140)
        if terminal["status"] == "offline":
            volume = random.randint(2, 20)
        for _ in range(volume):
            declined_probability = {"online": 0.08, "degraded": 0.22, "offline": 0.35}[
                terminal["status"]
            ]
            declined = random.random() < declined_probability
            code = "00"
            if declined:
                code = random.choices(
                    ["RC-05", "RC-51", "RC-91", "RC-96", "RC-12"],
                    [25, 38, 14, 16, 7],
                )[0]
            rows.append(
                {
                    "transaction_id": tx_id,
                    "station_id": terminal["station_id"],
                    "terminal_id": terminal["terminal_id"],
                    "timestamp": now - timedelta(minutes=random.randint(0, 60 * 72)),
                    "amount": round(random.uniform(8, 180), 2),
                    "payment_scheme": random.choices(SCHEMES, [32, 30, 8, 20, 10])[0],
                    "response_code": code,
                    "status": "declined" if declined else "approved",
                }
            )
            tx_id += 1
    return rows


def build_fuel_sales(
    transactions: list[dict],
    pumps: list[dict],
    now: datetime,
) -> list[dict]:
    """Build fuel sales linked to approved transactions and station pumps."""
    pumps_by_station: dict[int, list[dict]] = {}
    for pump in pumps:
        pumps_by_station.setdefault(pump["station_id"], []).append(pump)

    rows = []
    sale_id = 1
    for tx in transactions:
        if tx["status"] != "approved" or random.random() < 0.08:
            continue
        pump = random.choice(pumps_by_station[tx["station_id"]])
        liters = float(tx["amount"]) / FUEL_PRICE_PER_LITER[pump["fuel_type"]]
        rows.append(
            {
                "sale_id": sale_id,
                "transaction_id": tx["transaction_id"],
                "station_id": tx["station_id"],
                "pump_id": pump["pump_id"],
                "timestamp": tx["timestamp"],
                "fuel_type": pump["fuel_type"],
                "liters": round(liters, 2),
                "gross_amount": tx["amount"],
                "payment_scheme": tx["payment_scheme"],
                "sale_status": random.choices(
                    ["completed", "reconciled", "pending_reconciliation"],
                    [78, 18, 4],
                )[0],
            }
        )
        sale_id += 1

    for station_id, station_pumps in pumps_by_station.items():
        for _ in range(random.randint(0, 2)):
            pump = random.choice(station_pumps)
            liters = random.uniform(10, 95)
            rows.append(
                {
                    "sale_id": sale_id,
                    "transaction_id": "",
                    "station_id": station_id,
                    "pump_id": pump["pump_id"],
                    "timestamp": now - timedelta(minutes=random.randint(0, 60 * 72)),
                    "fuel_type": pump["fuel_type"],
                    "liters": round(liters, 2),
                    "gross_amount": round(liters * FUEL_PRICE_PER_LITER[pump["fuel_type"]], 2),
                    "payment_scheme": random.choice(["Cash", "Fleet Card", "GR Card"]),
                    "sale_status": random.choice(
                        ["manual_reconciliation", "pending_reconciliation"]
                    ),
                }
            )
            sale_id += 1
    return rows


def build_incidents(
    stations: list[dict],
    terminals: list[dict],
    transactions: list[dict],
    now: datetime,
) -> list[dict]:
    """Build operational incidents influenced by station health and payment declines."""
    terminals_by_station: dict[int, list[dict]] = {}
    declines_by_station: dict[int, int] = {}
    for terminal in terminals:
        terminals_by_station.setdefault(terminal["station_id"], []).append(terminal)
    for tx in transactions:
        if tx["status"] == "declined":
            declines_by_station[tx["station_id"]] = declines_by_station.get(tx["station_id"], 0) + 1

    rows = []
    incident_id = 1
    for station in stations:
        incident_count = random.randint(0, 2)
        if station["status"] != "active":
            incident_count += random.randint(1, 3)
        if declines_by_station.get(station["station_id"], 0) > 25:
            incident_count += 2
        for _ in range(incident_count):
            category = random.choices(
                ["payment", "connectivity", "terminal", "settlement"],
                [36, 28, 20, 16],
            )[0]
            severity = random.choices(["low", "medium", "high", "critical"], [22, 42, 28, 8])[0]
            status = random.choices(["open", "investigating", "resolved"], [22, 34, 44])[0]
            opened_at = now - timedelta(hours=random.randint(1, 120))
            terminal = random.choice(terminals_by_station[station["station_id"]])
            rows.append(
                {
                    "incident_id": incident_id,
                    "station_id": station["station_id"],
                    "terminal_id": terminal["terminal_id"],
                    "severity": severity,
                    "category": category,
                    "title": incident_title(category, station["city"]),
                    "root_cause": incident_root_cause(category, status),
                    "opened_at": opened_at,
                    "resolved_at": opened_at + timedelta(hours=random.randint(1, 18))
                    if status == "resolved"
                    else "",
                    "status": status,
                }
            )
            incident_id += 1
    return rows


def build_support_tickets(
    incidents: list[dict],
    stations: list[dict],
    now: datetime,
) -> list[dict]:
    """Build support tickets linked to incidents and SLA priorities."""
    rows = []
    ticket_id = 1
    priority_by_severity = {
        "low": ("P4", 48),
        "medium": ("P3", 24),
        "high": ("P2", 8),
        "critical": ("P1", 4),
    }
    for incident in incidents:
        priority, sla_hours = priority_by_severity[incident["severity"]]
        closed_at = incident["resolved_at"]
        rows.append(
            {
                "ticket_id": ticket_id,
                "incident_id": incident["incident_id"],
                "station_id": incident["station_id"],
                "priority": priority,
                "queue": random.choice(
                    ["L1 Payment", "L1 Connectivity", "L2 Gateway", "Field Ops"]
                ),
                "sla_target_hours": sla_hours,
                "opened_at": incident["opened_at"],
                "closed_at": closed_at,
                "status": "closed"
                if closed_at
                else random.choice(["open", "assigned", "pending_vendor"]),
            }
        )
        ticket_id += 1

    for station in random.sample(stations, 12):
        opened_at = now - timedelta(hours=random.randint(1, 96))
        status = random.choice(["open", "assigned", "closed"])
        rows.append(
            {
                "ticket_id": ticket_id,
                "incident_id": "",
                "station_id": station["station_id"],
                "priority": random.choice(["P2", "P3", "P4"]),
                "queue": random.choice(["L1 Payment", "L1 Connectivity", "Field Ops"]),
                "sla_target_hours": random.choice([8, 24, 48]),
                "opened_at": opened_at,
                "closed_at": opened_at + timedelta(hours=random.randint(1, 12))
                if status == "closed"
                else "",
                "status": status,
            }
        )
        ticket_id += 1
    return rows


def build_technician_interventions(tickets: list[dict], now: datetime) -> list[dict]:
    """Build field interventions linked to support tickets."""
    rows = []
    intervention_id = 1
    for ticket in tickets:
        needs_intervention = (
            ticket["queue"] == "Field Ops"
            or ticket["priority"] in {"P1", "P2"}
            or random.random() < 0.22
        )
        if not needs_intervention:
            continue
        started_at = max(
            ticket["opened_at"] + timedelta(hours=random.randint(1, 8)),
            now - timedelta(days=6),
        )
        is_finished = ticket["status"] == "closed" or random.random() > 0.28
        rows.append(
            {
                "intervention_id": intervention_id,
                "ticket_id": ticket["ticket_id"],
                "station_id": ticket["station_id"],
                "technician_team": random.choice(
                    ["North Field Ops", "West Field Ops", "South-East Field Ops", "Paris IDF Ops"]
                ),
                "intervention_type": random.choice(
                    ["terminal_reboot", "router_swap", "pinpad_replacement", "configuration_check"]
                ),
                "started_at": started_at,
                "ended_at": started_at + timedelta(hours=random.randint(1, 5))
                if is_finished
                else "",
                "outcome": random.choice(
                    ["resolved", "monitoring", "vendor_escalated", "parts_required"]
                    if is_finished
                    else ["in_progress", "waiting_access"]
                ),
            }
        )
        intervention_id += 1
    return rows


def incident_title(category: str, city: str) -> str:
    """Return a human-readable incident title for a category and city."""
    titles = {
        "payment": f"Elevated payment declines in {city}",
        "connectivity": f"Missed heartbeat and degraded network in {city}",
        "terminal": f"Terminal application instability in {city}",
        "settlement": f"Offline batch settlement pending in {city}",
    }
    return titles[category]


def incident_root_cause(category: str, status: str) -> str:
    """Return a root cause only for resolved incidents."""
    if status != "resolved":
        return ""
    causes = {
        "payment": "Issuer switch timeout spike",
        "connectivity": "Router SIM failover delay",
        "terminal": "Payment application restart required",
        "settlement": "Batch retry completed after gateway recovery",
    }
    return causes[category]


def build_site_health(stations: list[dict], incidents: list[dict], now: datetime) -> list[dict]:
    """Build station heartbeat and connectivity status snapshots."""
    impacted = {
        row["station_id"]
        for row in incidents
        if row["category"] == "connectivity" and row["status"] != "resolved"
    }
    rows = []
    for station in stations:
        is_impacted = station["station_id"] in impacted or station["status"] == "degraded"
        rows.append(
            {
                "station_id": station["station_id"],
                "heartbeat_at": now
                - timedelta(
                    minutes=random.randint(16, 95) if is_impacted else random.randint(0, 12)
                ),
                "connectivity_status": random.choices(
                    ["online", "degraded", "offline"],
                    [0.15, 0.55, 0.30] if is_impacted else [0.92, 0.07, 0.01],
                )[0],
            }
        )
    return rows


def build_network_events(stations: list[dict], terminals: list[dict], now: datetime) -> list[dict]:
    """Build network events related to stations and terminals."""
    terminals_by_station: dict[int, list[dict]] = {}
    for terminal in terminals:
        terminals_by_station.setdefault(terminal["station_id"], []).append(terminal)
    rows = []
    event_id = 1
    for station in stations:
        event_count = random.randint(0, 3) + (2 if station["status"] == "degraded" else 0)
        for _ in range(event_count):
            terminal = random.choice(terminals_by_station[station["station_id"]])
            severity = random.choices(["low", "medium", "high"], [30, 45, 25])[0]
            started_at = now - timedelta(hours=random.randint(1, 72), minutes=random.randint(0, 59))
            rows.append(
                {
                    "event_id": event_id,
                    "station_id": station["station_id"],
                    "terminal_id": terminal["terminal_id"],
                    "event_type": random.choice(
                        ["missed_heartbeat", "high_latency", "packet_loss", "gateway_timeout"]
                    ),
                    "severity": severity,
                    "started_at": started_at,
                    "ended_at": started_at + timedelta(minutes=random.randint(5, 90))
                    if random.random() > 0.35
                    else "",
                    "packet_loss_pct": round(random.uniform(0, 18 if severity == "high" else 7), 2),
                    "latency_ms": random.randint(60, 1500 if severity == "high" else 450),
                }
            )
            event_id += 1
    return rows


def build_deployments(stations: list[dict], now: datetime) -> list[dict]:
    """Build application deployment records per station."""
    return [
        {
            "deployment_id": idx,
            "station_id": station["station_id"],
            "application_version": random.choices(APP_VERSIONS, [8, 22, 35, 35])[0],
            "deployment_date": (now - timedelta(days=random.randint(1, 120))).date(),
        }
        for idx, station in enumerate(stations, start=1)
    ]


def build_settlement_batches(
    terminals: list[dict],
    transactions: list[dict],
    now: datetime,
) -> list[dict]:
    """Build settlement batches linked to terminal transaction activity."""
    tx_by_terminal: dict[int, list[dict]] = {}
    for tx in transactions:
        tx_by_terminal.setdefault(tx["terminal_id"], []).append(tx)
    rows = []
    batch_id = 1
    for terminal in terminals:
        for day_offset in range(3):
            terminal_txs = tx_by_terminal.get(terminal["terminal_id"], [])
            count = min(len(terminal_txs), random.randint(5, 55))
            amount = sum(float(tx["amount"]) for tx in terminal_txs[:count])
            status = random.choices(["settled", "pending", "failed", "retrying"], [76, 12, 5, 7])[0]
            opened_at = now - timedelta(days=day_offset, hours=random.randint(1, 8))
            rows.append(
                {
                    "batch_id": batch_id,
                    "station_id": terminal["station_id"],
                    "terminal_id": terminal["terminal_id"],
                    "opened_at": opened_at,
                    "closed_at": opened_at + timedelta(hours=random.randint(1, 3))
                    if status == "settled"
                    else "",
                    "transaction_count": count,
                    "total_amount": round(amount, 2),
                    "settlement_status": status,
                    "retry_count": random.randint(1, 4) if status in {"failed", "retrying"} else 0,
                }
            )
            batch_id += 1
    return rows


def build_alerts(incidents: list[dict], network_events: list[dict]) -> list[dict]:
    """Build active alerts from unresolved incidents and open network events."""
    rows = []
    alert_id = 1
    for incident in incidents:
        if incident["status"] == "resolved":
            continue
        rows.append(
            {
                "alert_id": alert_id,
                "station_id": incident["station_id"],
                "terminal_id": incident["terminal_id"],
                "alert_type": f"{incident['category']}_incident",
                "severity": incident["severity"],
                "message": incident["title"],
                "created_at": incident["opened_at"],
                "acknowledged": random.random() > 0.35,
            }
        )
        alert_id += 1
    for event in network_events:
        if event["ended_at"]:
            continue
        rows.append(
            {
                "alert_id": alert_id,
                "station_id": event["station_id"],
                "terminal_id": event["terminal_id"],
                "alert_type": event["event_type"],
                "severity": event["severity"],
                "message": f"{event['event_type']} detected on payment terminal",
                "created_at": event["started_at"],
                "acknowledged": random.random() > 0.45,
            }
        )
        alert_id += 1
    return rows


def write_csv(path: Path, rows: list[dict]) -> None:
    """Write rows to a CSV file when the table has generated data."""
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
