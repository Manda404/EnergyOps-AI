"""Controlled analytical queries that return chart-ready EnergyOps-AI data."""

from typing import Any

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

PAYMENT_SCHEMES = ("Visa", "Mastercard", "Amex", "Fleet Card", "GR Card")


class AnalysisService:
    """Run approved operational analyses against PostgreSQL."""

    def __init__(self, engine: Engine):
        """Store the SQLAlchemy engine used by analytical queries."""
        self.engine = engine

    def transaction_volume_by_hour(self, payment_scheme: str | None = None) -> dict[str, Any]:
        """Return hourly transaction volume over the last 24 hours, optionally for one scheme."""
        query = """
        SELECT date_trunc('hour', timestamp) AS hour, COUNT(*) AS transactions
        FROM transactions
        WHERE timestamp >= NOW() - INTERVAL '24 hours'
          AND (CAST(:scheme AS text) IS NULL OR payment_scheme = :scheme)
        GROUP BY 1
        ORDER BY 1
        """
        scope = f" ({payment_scheme})" if payment_scheme else ""
        return self._frame_result(
            query,
            f"Transaction volume{scope} over the last 24 hours.",
            chart={"type": "line", "x": "hour", "y": "transactions"},
            params={"scheme": payment_scheme},
        )

    def decline_rate_by_scheme(self) -> dict[str, Any]:
        """Return card-scheme decline rates for comparison charts."""
        query = """
        SELECT payment_scheme,
               COUNT(*) AS total,
               SUM(CASE WHEN status = 'declined' THEN 1 ELSE 0 END) AS declined
        FROM transactions
        GROUP BY payment_scheme
        ORDER BY payment_scheme
        """
        result = self._frame_result(
            query,
            "Decline rate by payment scheme.",
            chart={"type": "bar", "x": "payment_scheme", "y": "decline_rate_pct"},
        )
        rows = result["rows"]
        for row in rows:
            row["decline_rate_pct"] = (
                round(100 * row["declined"] / row["total"], 2) if row["total"] else 0
            )
        result["chart"] = {"type": "bar", "x": "payment_scheme", "y": "decline_rate_pct"}
        return result

    def incidents_by_station(self) -> dict[str, Any]:
        """Return the top stations by incident count."""
        query = """
        SELECT
          s.station_name,
          s.city,
          s.region,
          COUNT(i.incident_id) AS incident_count,
          SUM(CASE WHEN i.status <> 'resolved' THEN 1 ELSE 0 END) AS open_incidents
        FROM stations s
        LEFT JOIN incidents i ON i.station_id = s.station_id
        GROUP BY s.station_name, s.city, s.region
        ORDER BY incident_count DESC, open_incidents DESC
        LIMIT 12
        """
        return self._frame_result(
            query,
            "Top stations by incident count.",
            chart={"type": "bar", "x": "station_name", "y": "incident_count"},
        )

    def incidents_by_category(self) -> dict[str, Any]:
        """Return incident distribution by category and severity."""
        query = """
        SELECT category, severity, COUNT(*) AS incident_count
        FROM incidents
        GROUP BY category, severity
        ORDER BY incident_count DESC
        """
        return self._frame_result(
            query,
            "Incident distribution by category and severity.",
            chart={"type": "bar", "x": "category", "y": "incident_count"},
        )

    def fuel_sales_by_region(self) -> dict[str, Any]:
        """Return fuel sales totals by French region."""
        query = """
        SELECT
          s.region,
          ROUND(SUM(fs.liters), 2) AS liters_sold,
          ROUND(SUM(fs.gross_amount), 2) AS gross_sales,
          COUNT(*) AS sales_count
        FROM fuel_sales fs
        JOIN stations s ON s.station_id = fs.station_id
        WHERE fs.timestamp >= NOW() - INTERVAL '72 hours'
        GROUP BY s.region
        ORDER BY gross_sales DESC
        """
        return self._frame_result(
            query,
            "Fuel sales by region over the last 72 hours.",
            chart={"type": "bar", "x": "region", "y": "gross_sales"},
        )

    def overdue_tickets(self) -> dict[str, Any]:
        """Return support tickets that are currently outside their SLA target."""
        query = """
        SELECT
          st.priority,
          st.queue,
          COUNT(*) AS overdue_tickets,
          ROUND(AVG(EXTRACT(EPOCH FROM (NOW() - st.opened_at)) / 3600), 2) AS avg_age_hours
        FROM support_tickets st
        WHERE st.closed_at IS NULL
          AND st.opened_at + (st.sla_target_hours || ' hours')::interval < NOW()
        GROUP BY st.priority, st.queue
        ORDER BY st.priority, overdue_tickets DESC
        """
        return self._frame_result(
            query,
            "Support tickets currently outside SLA.",
            chart={"type": "bar", "x": "queue", "y": "overdue_tickets"},
        )

    def open_interventions(self) -> dict[str, Any]:
        """Return currently open field interventions grouped for charts."""
        query = """
        SELECT
          ti.technician_team,
          ti.intervention_type,
          COUNT(*) AS open_interventions
        FROM technician_interventions ti
        WHERE ti.ended_at IS NULL
        GROUP BY ti.technician_team, ti.intervention_type
        ORDER BY open_interventions DESC
        """
        return self._frame_result(
            query,
            "Open field interventions by team and intervention type.",
            chart={"type": "bar", "x": "technician_team", "y": "open_interventions"},
        )

    def settlement_risk(self) -> dict[str, Any]:
        """Return stations with pending or failed settlement batches."""
        query = """
        SELECT
          s.station_name,
          s.city,
          COUNT(*) AS pending_batches,
          SUM(b.total_amount) AS amount_at_risk,
          MAX(b.retry_count) AS max_retry_count
        FROM settlement_batches b
        JOIN stations s ON s.station_id = b.station_id
        WHERE b.settlement_status <> 'settled'
        GROUP BY s.station_name, s.city
        ORDER BY amount_at_risk DESC
        LIMIT 12
        """
        return self._frame_result(
            query,
            "Stations with pending or failed settlement batches.",
            chart={"type": "bar", "x": "station_name", "y": "amount_at_risk"},
        )

    def error_spikes(self) -> dict[str, Any]:
        """Return stations with elevated declined payment response codes."""
        query = """
        SELECT station_id, response_code, COUNT(*) AS occurrences
        FROM transactions
        WHERE timestamp >= NOW() - INTERVAL '24 hours'
          AND status = 'declined'
        GROUP BY station_id, response_code
        HAVING COUNT(*) >= 5
        ORDER BY occurrences DESC
        """
        return self._frame_result(
            query,
            "Stations with elevated declined response codes.",
            chart={"type": "bar", "x": "station_id", "y": "occurrences"},
        )

    def run_for_question(self, question: str) -> dict[str, Any]:
        """Select the best controlled analysis for the user question."""
        q = question.lower()
        scheme = next((name for name in PAYMENT_SCHEMES if name.lower() in q), None)
        if "incident" in q and ("station" in q or "site" in q):
            return self.incidents_by_station()
        if "incident" in q and ("catégorie" in q or "categorie" in q or "severity" in q):
            return self.incidents_by_category()
        if "vente" in q or "ventes" in q or "carburant" in q or "litre" in q:
            return self.fuel_sales_by_region()
        if "ticket" in q or "sla" in q:
            return self.overdue_tickets()
        if "intervention" in q or "technicien" in q or "terrain" in q:
            return self.open_interventions()
        if "settlement" in q or "batch" in q or "compensation" in q:
            return self.settlement_risk()
        if "visa" in q or "mastercard" in q or "compare" in q or "taux" in q:
            return self.decline_rate_by_scheme()
        if "hausse" in q or "anormale" in q or "erreur" in q:
            return self.error_spikes()
        return self.transaction_volume_by_hour(scheme)

    def _frame_result(
        self,
        query: str,
        summary: str,
        chart: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute an analysis SQL query and format rows, columns and chart metadata."""
        with self.engine.connect() as conn:
            rows = [dict(row._mapping) for row in conn.execute(text(query), params or {})]
        frame = pd.DataFrame(rows)
        return {
            "summary": summary,
            "rows": frame.to_dict(orient="records") if not frame.empty else [],
            "columns": list(frame.columns),
            "chart": chart,
        }
