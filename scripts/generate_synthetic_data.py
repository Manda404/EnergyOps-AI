from __future__ import annotations

import csv
import random
from datetime import UTC, datetime, timedelta
from pathlib import Path

REGIONS = ["Nord", "Sud", "Est", "Ouest", "Centre"]
SCHEMES = ["Visa", "Mastercard", "Amex", "FuelCard"]
RESPONSE_CODES = ["00", "RC-51", "RC-91", "RC-96", "RC-05"]


def main() -> None:
    out = Path("data/synthetic")
    out.mkdir(parents=True, exist_ok=True)
    now = datetime.now(UTC).replace(tzinfo=None)

    stations = [
        {
            "station_id": sid,
            "station_name": f"Station {sid}",
            "region": random.choice(REGIONS),
            "status": random.choice(["active", "active", "active", "maintenance"]),
            "latitude": round(43 + random.random() * 7, 6),
            "longitude": round(-1 + random.random() * 8, 6),
        }
        for sid in range(401, 431)
    ]
    write_csv(out / "stations.csv", stations)

    terminals = []
    for station in stations:
        for offset in range(1, 4):
            terminals.append(
                {
                    "terminal_id": station["station_id"] * 10 + offset,
                    "station_id": station["station_id"],
                    "software_version": random.choice(["4.8.1", "4.9.0", "5.0.2"]),
                    "status": random.choice(["online", "online", "offline"]),
                    "last_seen": now - timedelta(minutes=random.randint(0, 90)),
                }
            )
    write_csv(out / "terminals.csv", terminals)

    transactions = []
    for tx_id in range(1, 2001):
        terminal = random.choice(terminals)
        declined = random.random() < 0.14
        transactions.append(
            {
                "transaction_id": tx_id,
                "station_id": terminal["station_id"],
                "terminal_id": terminal["terminal_id"],
                "timestamp": now - timedelta(minutes=random.randint(0, 60 * 48)),
                "amount": round(random.uniform(8, 130), 2),
                "payment_scheme": random.choice(SCHEMES),
                "response_code": random.choice(RESPONSE_CODES[1:]) if declined else "00",
                "status": "declined" if declined else "approved",
            }
        )
    write_csv(out / "transactions.csv", transactions)

    incidents = [
        {
            "incident_id": idx,
            "station_id": random.choice(stations)["station_id"],
            "severity": random.choice(["low", "medium", "high"]),
            "category": random.choice(["payment", "connectivity", "terminal", "settlement"]),
            "opened_at": now - timedelta(hours=random.randint(1, 120)),
            "resolved_at": "",
            "status": random.choice(["open", "investigating", "resolved"]),
        }
        for idx in range(1, 81)
    ]
    write_csv(out / "incidents.csv", incidents)

    health = [
        {
            "station_id": station["station_id"],
            "heartbeat_at": now - timedelta(minutes=random.randint(0, 60)),
            "connectivity_status": random.choice(["online", "online", "degraded", "offline"]),
        }
        for station in stations
    ]
    write_csv(out / "site_health.csv", health)

    deployments = [
        {
            "deployment_id": idx,
            "station_id": station["station_id"],
            "application_version": random.choice(["2026.07.1", "2026.08.0", "2026.08.2"]),
            "deployment_date": (now - timedelta(days=random.randint(1, 90))).date(),
        }
        for idx, station in enumerate(stations, start=1)
    ]
    write_csv(out / "deployments.csv", deployments)


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()

