from typing import Any

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine


class AnalysisService:
    def __init__(self, engine: Engine):
        self.engine = engine

    def transaction_volume_by_hour(self) -> dict[str, Any]:
        query = """
        SELECT date_trunc('hour', timestamp) AS hour, COUNT(*) AS transactions
        FROM transactions
        WHERE timestamp >= NOW() - INTERVAL '24 hours'
        GROUP BY 1
        ORDER BY 1
        """
        return self._frame_result(query, "Transaction volume over the last 24 hours.")

    def decline_rate_by_scheme(self) -> dict[str, Any]:
        query = """
        SELECT payment_scheme,
               COUNT(*) AS total,
               SUM(CASE WHEN status = 'declined' THEN 1 ELSE 0 END) AS declined
        FROM transactions
        GROUP BY payment_scheme
        ORDER BY payment_scheme
        """
        result = self._frame_result(query, "Decline rate by payment scheme.")
        rows = result["rows"]
        for row in rows:
            row["decline_rate_pct"] = (
                round(100 * row["declined"] / row["total"], 2) if row["total"] else 0
            )
        return result

    def error_spikes(self) -> dict[str, Any]:
        query = """
        SELECT station_id, response_code, COUNT(*) AS occurrences
        FROM transactions
        WHERE timestamp >= NOW() - INTERVAL '24 hours'
          AND status = 'declined'
        GROUP BY station_id, response_code
        HAVING COUNT(*) >= 5
        ORDER BY occurrences DESC
        """
        return self._frame_result(query, "Stations with elevated declined response codes.")

    def run_for_question(self, question: str) -> dict[str, Any]:
        q = question.lower()
        if "visa" in q or "mastercard" in q or "compare" in q or "taux" in q:
            return self.decline_rate_by_scheme()
        if "hausse" in q or "anormale" in q or "erreur" in q:
            return self.error_spikes()
        return self.transaction_volume_by_hour()

    def _frame_result(self, query: str, summary: str) -> dict[str, Any]:
        with self.engine.connect() as conn:
            rows = [dict(row._mapping) for row in conn.execute(text(query)).fetchall()]
        frame = pd.DataFrame(rows)
        return {
            "summary": summary,
            "rows": frame.to_dict(orient="records") if not frame.empty else [],
            "columns": list(frame.columns),
        }
