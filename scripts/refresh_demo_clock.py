"""Shift every demo timestamp so the dataset's latest transaction is "now".

The synthetic data is a snapshot: without this, heartbeats age past 15 minutes and
"last 24 hours" windows empty out as time passes. Shifting keeps every gap between
events intact, so the data stays coherent.
"""

import argparse
import time

from load_postgres import DATE_COLUMNS
from sqlalchemy import text

from backend.app.database.session import create_db_engine

# Day-precision columns (station opening, deployment date) do not need to follow the clock.
TIMESTAMP_COLUMNS = {
    table: columns
    for table, columns in DATE_COLUMNS.items()
    if table not in {"stations", "deployments"}
}


def shift_to_now(engine) -> float:
    """Move all timestamps forward by the time elapsed since the latest transaction."""
    with engine.begin() as conn:
        delta = conn.execute(
            text("SELECT (NOW() AT TIME ZONE 'utc') - MAX(timestamp) FROM transactions")
        ).scalar()
        if delta is None or delta.total_seconds() < 1:
            return 0.0
        for table, columns in TIMESTAMP_COLUMNS.items():
            assignments = ", ".join(f'"{column}" = "{column}" + :delta' for column in columns)
            conn.execute(text(f"UPDATE {table} SET {assignments}"), {"delta": delta})
    return delta.total_seconds()


def main() -> None:
    """Shift once, or every N seconds with --every to keep a live demo current."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--every", type=int, default=0, help="repeat every N seconds")
    args = parser.parse_args()
    engine = create_db_engine()
    while True:
        print(f"Données de démo décalées de {shift_to_now(engine) / 60:.1f} min", flush=True)
        if not args.every:
            return
        time.sleep(args.every)


if __name__ == "__main__":
    main()
