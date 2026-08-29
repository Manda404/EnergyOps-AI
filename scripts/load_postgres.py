from pathlib import Path

import pandas as pd
from sqlalchemy import text

from backend.app.database.session import create_db_engine


def main() -> None:
    engine = create_db_engine()
    schema = Path("backend/app/database/schema.sql").read_text(encoding="utf-8")
    data = Path("data/synthetic")
    with engine.begin() as conn:
        conn.execute(text(schema))
        tables = [
            "stations",
            "terminals",
            "transactions",
            "incidents",
            "site_health",
            "deployments",
        ]
        for table in tables:
            csv_path = data / f"{table}.csv"
            if csv_path.exists():
                conn.execute(text(f"TRUNCATE TABLE {table} RESTART IDENTITY CASCADE"))
                frame = pd.read_csv(csv_path)
                frame.to_sql(table, conn, if_exists="append", index=False)


if __name__ == "__main__":
    main()
