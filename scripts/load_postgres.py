"""Load the generated EnergyOps-AI relational dataset into PostgreSQL."""

from pathlib import Path

import pandas as pd
from sqlalchemy import text

from backend.app.database.session import create_db_engine

DATE_COLUMNS = {
    "stations": ["opened_at"],
    "terminals": ["last_seen"],
    "transactions": ["timestamp"],
    "fuel_sales": ["timestamp"],
    "incidents": ["opened_at", "resolved_at"],
    "support_tickets": ["opened_at", "closed_at"],
    "technician_interventions": ["started_at", "ended_at"],
    "site_health": ["heartbeat_at"],
    "network_events": ["started_at", "ended_at"],
    "deployments": ["deployment_date"],
    "settlement_batches": ["opened_at", "closed_at"],
    "alerts": ["created_at"],
}

STRING_COLUMNS = {
    "stations": {"department": "string"},
    "transactions": {"response_code": "string"},
    "response_codes": {"response_code": "string"},
}


def main() -> None:
    """Recreate the application tables and load CSV files in dependency order."""
    engine = create_db_engine()
    schema = Path("backend/app/database/schema.sql").read_text(encoding="utf-8")
    data = Path("data/synthetic")
    with engine.begin() as conn:
        conn.execute(
            text(
                """
                DROP TABLE IF EXISTS alerts CASCADE;
                DROP TABLE IF EXISTS settlement_batches CASCADE;
                DROP TABLE IF EXISTS deployments CASCADE;
                DROP TABLE IF EXISTS network_events CASCADE;
                DROP TABLE IF EXISTS site_health CASCADE;
                DROP TABLE IF EXISTS technician_interventions CASCADE;
                DROP TABLE IF EXISTS support_tickets CASCADE;
                DROP TABLE IF EXISTS incidents CASCADE;
                DROP TABLE IF EXISTS fuel_sales CASCADE;
                DROP TABLE IF EXISTS transactions CASCADE;
                DROP TABLE IF EXISTS pumps CASCADE;
                DROP TABLE IF EXISTS terminals CASCADE;
                DROP TABLE IF EXISTS response_codes CASCADE;
                DROP TABLE IF EXISTS stations CASCADE;
                """
            )
        )
        conn.execute(text(schema))
        tables = [
            "stations",
            "response_codes",
            "terminals",
            "pumps",
            "transactions",
            "fuel_sales",
            "incidents",
            "support_tickets",
            "technician_interventions",
            "site_health",
            "network_events",
            "deployments",
            "settlement_batches",
            "alerts",
        ]
        for table in tables:
            csv_path = data / f"{table}.csv"
            if csv_path.exists():
                conn.execute(text(f"TRUNCATE TABLE {table} RESTART IDENTITY CASCADE"))
                frame = pd.read_csv(
                    csv_path,
                    dtype=STRING_COLUMNS.get(table),
                    parse_dates=DATE_COLUMNS.get(table, []),
                )
                frame = frame.where(pd.notnull(frame), None)
                frame.to_sql(table, conn, if_exists="append", index=False)


if __name__ == "__main__":
    main()
