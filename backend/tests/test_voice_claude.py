from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from langchain_core.prompts import ChatPromptTemplate

from backend.app.api.audio import LIMIT, audio_router
from backend.app.core.settings import Settings, get_settings
from backend.app.llm.client import LLMClient


def settings():
    return Settings(
        _env_file=None, llm_provider="anthropic", anthropic_api_key="test",
        llm_model="claude-haiku-5-5", groq_api_key="voice",
    )


@patch("requests.post")
def test_claude_json_and_sql_prompt(post):
    client = LLMClient(settings())
    post.return_value.json.return_value = {"content": [
        {"type": "thinking"}, {"type": "text", "text": '{"ok":true}'},
    ]}
    assert client.chat_json("router", "question") == {"ok": True}
    assert post.call_args.kwargs["json"]["model"] == "claude-haiku-5-5"
    post.return_value.json.return_value = {"content": [{"type": "text", "text": "SELECT 1"}]}
    chain = ChatPromptTemplate.from_template("{q}") | client.as_langchain_chat_model()
    assert chain.invoke({"q": "test"}) == "SELECT 1"


@patch("requests.post")
def test_audio(post):
    app = FastAPI()
    app.include_router(audio_router)
    app.dependency_overrides[get_settings] = settings
    client = TestClient(app)

    def upload(data, mime="audio/webm"):
        return client.post("/api/v1/audio/transcriptions", files={"file": ("voice", data, mime)})

    assert upload(b"").status_code == 400
    assert upload(b"x", "text/plain").status_code == 415
    assert upload(b"x" * (LIMIT + 1)).status_code == 413
    post.assert_not_called()
    post.return_value.json.return_value = {"text": " Bonjour "}
    assert upload(b"audio").json() == {"text": "Bonjour"}
    assert post.call_args.kwargs["data"]["language"] == "fr"
    post.return_value.json.return_value = {}
    assert upload(b"audio").status_code == 502
