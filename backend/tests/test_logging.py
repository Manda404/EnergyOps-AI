from backend.app.core.settings import Settings
from backend.app.observability.logging import configure_logging, get_logger


def test_loguru_file_logger_writes_energyops_log(tmp_path):
    """Verify that Loguru writes runtime events to the configured EnergyOps-AI log file."""
    log_file = tmp_path / "EnergyOps-AI.log"
    settings = Settings(
        log_level="INFO",
        log_file_path=log_file,
        log_rotation="1 MB",
        log_retention="1 day",
        log_enqueue=False,
    )

    configure_logging(settings)
    get_logger(component="test").info("EnergyOps-AI logger smoke test")

    assert log_file.exists()
    assert "EnergyOps-AI logger smoke test" in log_file.read_text(encoding="utf-8")
