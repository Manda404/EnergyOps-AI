from backend.app.analysis.tools import AnalysisService


class AnalysisAgent:
    def __init__(self, analysis_service: AnalysisService):
        self.analysis_service = analysis_service

    def run(self, question: str) -> dict:
        return self.analysis_service.run_for_question(question)

