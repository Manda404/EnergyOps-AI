from backend.app.security.sql_validator import validate_readonly_sql


def test_select_is_allowed_and_limited():
    result = validate_readonly_sql("SELECT * FROM stations", default_limit=10)
    assert result.valid
    assert result.sql is not None
    assert "LIMIT" in result.sql.upper()


def test_drop_is_refused():
    result = validate_readonly_sql("DROP TABLE stations")
    assert not result.valid


def test_delete_is_refused():
    result = validate_readonly_sql("DELETE FROM transactions")
    assert not result.valid


def test_unknown_table_is_refused():
    result = validate_readonly_sql("SELECT * FROM users")
    assert not result.valid

