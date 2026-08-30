"""SQL safety validation for model-generated EnergyOps-AI queries."""

from dataclasses import dataclass

import sqlglot
from sqlglot import exp

FORBIDDEN_KEYWORDS = {
    "INSERT",
    "UPDATE",
    "DELETE",
    "DROP",
    "ALTER",
    "TRUNCATE",
    "CREATE",
    "GRANT",
    "REVOKE",
    "MERGE",
    "CALL",
    "COPY",
}

ALLOWED_TABLES = {
    "stations",
    "transactions",
    "fuel_sales",
    "terminals",
    "pumps",
    "incidents",
    "support_tickets",
    "technician_interventions",
    "site_health",
    "response_codes",
    "network_events",
    "deployments",
    "settlement_batches",
    "alerts",
}


@dataclass(frozen=True)
class SQLValidationResult:
    """Result returned after validating a generated SQL statement."""

    valid: bool
    sql: str | None = None
    error: str | None = None


def validate_readonly_sql(sql: str, default_limit: int = 100) -> SQLValidationResult:
    """Allow only SELECT statements over the approved operational tables."""
    normalized = sql.strip().rstrip(";")
    upper = normalized.upper()
    if any(keyword in upper.split() for keyword in FORBIDDEN_KEYWORDS):
        return SQLValidationResult(False, error="Only SELECT queries are allowed.")

    try:
        parsed = sqlglot.parse_one(normalized, read="postgres")
    except sqlglot.errors.ParseError as exc:
        return SQLValidationResult(False, error=f"Invalid SQL: {exc}")

    if not isinstance(parsed, exp.Select):
        return SQLValidationResult(False, error="Only SELECT statements are allowed.")

    referenced_tables = {table.name for table in parsed.find_all(exp.Table)}
    disallowed = referenced_tables - ALLOWED_TABLES
    if disallowed:
        return SQLValidationResult(False, error=f"Disallowed table(s): {', '.join(disallowed)}")

    if parsed.args.get("limit") is None:
        parsed = parsed.limit(default_limit)

    return SQLValidationResult(True, sql=parsed.sql(dialect="postgres"))
