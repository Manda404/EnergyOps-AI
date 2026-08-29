from backend.app.services.sql_service import SQLService


def build_sql_from_question(question: str) -> str:
    q = question.lower()
    if "heartbeat" in q or "hors ligne" in q or "offline" in q:
        return """
        SELECT s.station_id, s.station_name, s.region, h.heartbeat_at, h.connectivity_status
        FROM site_health h
        JOIN stations s ON s.station_id = h.station_id
        WHERE h.heartbeat_at < NOW() - INTERVAL '15 minutes'
           OR h.connectivity_status <> 'online'
        ORDER BY h.heartbeat_at ASC
        """
    if "taux" in q and ("refus" in q or "refusées" in q or "decline" in q):
        return """
        SELECT
          COUNT(*) AS total_transactions,
          SUM(CASE WHEN status = 'declined' THEN 1 ELSE 0 END) AS declined_transactions,
          ROUND(
            100.0 * SUM(CASE WHEN status = 'declined' THEN 1 ELSE 0 END)
            / NULLIF(COUNT(*), 0),
            2
          ) AS decline_rate_pct
        FROM transactions
        WHERE timestamp >= CURRENT_DATE
        """
    if "version" in q:
        return """
        SELECT s.region, s.station_id, s.station_name, d.application_version, d.deployment_date
        FROM deployments d
        JOIN stations s ON s.station_id = d.station_id
        ORDER BY d.deployment_date DESC
        """
    if "incident" in q:
        return """
        SELECT i.incident_id, s.station_name, i.severity, i.category, i.status, i.opened_at
        FROM incidents i
        JOIN stations s ON s.station_id = i.station_id
        ORDER BY i.opened_at DESC
        """
    return """
    SELECT transaction_id, station_id, terminal_id, timestamp, amount,
           payment_scheme, response_code, status
    FROM transactions
    ORDER BY timestamp DESC
    """


class SQLAgent:
    def __init__(self, sql_service: SQLService):
        self.sql_service = sql_service

    def run(self, question: str) -> tuple[str, list[dict]]:
        sql = build_sql_from_question(question)
        return self.sql_service.execute_readonly(sql)
