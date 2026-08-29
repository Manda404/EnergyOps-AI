from pydantic import BaseModel


class MetricsResponse(BaseModel):
    requests: int
    errors: int
    agent_routes: dict[str, int]

