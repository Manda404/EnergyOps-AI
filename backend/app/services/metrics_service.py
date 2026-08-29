from collections import Counter


class MetricsService:
    def __init__(self) -> None:
        self.requests = 0
        self.errors = 0
        self.agent_routes: Counter[str] = Counter()

    def record_request(self, agents: list[str]) -> None:
        self.requests += 1
        for agent in agents:
            self.agent_routes[agent] += 1

    def record_error(self) -> None:
        self.errors += 1

    def snapshot(self) -> dict:
        return {
            "requests": self.requests,
            "errors": self.errors,
            "agent_routes": dict(self.agent_routes),
        }

