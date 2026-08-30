"""Thin agent wrapper around the controlled analysis service."""

from backend.app.analysis.tools import AnalysisService


class AnalysisAgent:
    """Delegate analytical questions to approved Pandas/SQL tools."""

    def __init__(self, analysis_service: AnalysisService):
        """Store the analysis service dependency."""
        self.analysis_service = analysis_service

    def run(self, question: str) -> dict:
        """Run the analysis best matching the user's question."""
        return self.analysis_service.run_for_question(question)
