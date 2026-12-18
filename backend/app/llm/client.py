"""LLM provider adapter used by EnergyOps-AI agents."""

import json
from typing import Any

import requests
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableLambda
from langsmith import traceable
from langsmith.run_helpers import get_current_run_tree

from backend.app.core.settings import Settings


def _chat_inputs(inputs: dict[str, Any]) -> dict[str, Any]:
    """Show a raw HTTP call in LangSmith as chat messages, never with the client or its keys."""
    return {
        "messages": [
            {"role": "system", "content": inputs.get("system", "")},
            {"role": "user", "content": inputs.get("user", "")},
        ]
    }


def _record_llm_run(model: str, input_tokens: int | None = None, output_tokens: int | None = None):
    """Attach model name and token usage to the current LangSmith llm run (no-op when untraced)."""
    run = get_current_run_tree()
    if run is None:
        return
    run.add_metadata({"ls_model_name": model})
    if input_tokens is not None and output_tokens is not None:
        run.set(
            usage_metadata={
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "total_tokens": input_tokens + output_tokens,
            }
        )


class LLMClient:
    """Provide a small, provider-neutral API over the configured LLM backend."""

    def __init__(self, settings: Settings):
        """Store application settings for later provider selection."""
        self.settings = settings

    @property
    def available(self) -> bool:
        """Return whether the configured provider has the minimum credentials available."""
        provider = self.settings.llm_provider.lower()
        if provider == "anthropic":
            return bool(self.settings.anthropic_api_key)
        if provider == "groq":
            return self.settings.groq_api_key is not None
        if provider in {"huggingface", "hf"}:
            return self.settings.huggingface_api_key is not None
        return False

    def chat_json(self, system: str, user: str) -> dict[str, Any] | None:
        """Call the chat model and parse a JSON object from its response."""
        content = self.chat(system, user, response_format={"type": "json_object"})
        if not content:
            return None
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            start = content.find("{")
            end = content.rfind("}")
            if start >= 0 and end > start:
                try:
                    return json.loads(content[start : end + 1])
                except json.JSONDecodeError:
                    return None
        return None

    def chat(
        self,
        system: str,
        user: str,
        response_format: dict[str, str] | None = None,
    ) -> str | None:
        """Return a plain text chat completion, or ``None`` when the provider fails."""
        if not self.available:
            return None
        provider = self.settings.llm_provider.lower()
        try:
            if provider == "anthropic":
                if response_format:
                    system += "\nReturn only a valid JSON object."
                return self._chat_anthropic(system, user)
            if provider == "groq":
                return self._chat_groq_langchain(
                    system,
                    user,
                    response_format=response_format,
                ) or self._chat_groq_http(system, user, response_format=response_format)
            if provider in {"huggingface", "hf"}:
                return self._chat_huggingface(system, user)
        except Exception:  # noqa: BLE001
            return None
        return None

    def as_langchain_chat_model(self) -> Any | None:
        """Build the LangChain chat model for agents that need LCEL chains."""
        if not self.available:
            return None
        provider = self.settings.llm_provider.lower()
        if provider == "anthropic":
            return RunnableLambda(self._invoke_prompt)
        if provider == "groq" and self.settings.groq_api_key is not None:
            try:
                from langchain_groq import ChatGroq
            except ImportError:
                return None

            return ChatGroq(
                api_key=self.settings.groq_api_key.get_secret_value(),
                model=self.settings.llm_model,
                temperature=0,
                timeout=self.settings.llm_timeout_seconds,
            )
        if provider in {"huggingface", "hf"} and self.settings.huggingface_api_key is not None:
            return RunnableLambda(self._invoke_prompt)
        return None

    def _invoke_prompt(self, prompt_value: Any) -> str:
        """Adapt a LangChain prompt value to a text endpoint."""
        messages = prompt_value.to_messages() if hasattr(prompt_value, "to_messages") else []
        system_parts = []
        user_parts = []
        for message in messages:
            content = str(getattr(message, "content", ""))
            if isinstance(message, SystemMessage):
                system_parts.append(content)
            else:
                user_parts.append(content)
        system = "\n".join(system_parts)
        user = "\n".join(user_parts) if user_parts else str(prompt_value)
        return self.chat(system, user) or ""

    # Raw HTTP providers are not seen by LangChain's tracer: trace them as llm runs so they nest
    # under the agent node with model and token usage. Groq via LangChain is already traced.
    @traceable(
        run_type="llm",
        name="anthropic.messages",
        metadata={"ls_provider": "anthropic"},
        process_inputs=_chat_inputs,
    )
    def _chat_anthropic(self, system: str, user: str) -> str | None:
        key = self.settings.anthropic_api_key
        if not key:
            return None
        response = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": key.get_secret_value(), "anthropic-version": "2023-06-01"},
            json={
                "model": self.settings.llm_model,
                "max_tokens": 4096,
                "system": system,
                "messages": [{"role": "user", "content": user}],
            },
            timeout=self.settings.llm_timeout_seconds,
            allow_redirects=False,
        )
        response.raise_for_status()
        data = response.json()
        usage = data.get("usage") or {}
        _record_llm_run(
            self.settings.llm_model, usage.get("input_tokens"), usage.get("output_tokens")
        )
        return "\n".join(
            part["text"] for part in data["content"] if part["type"] == "text"
        ).strip() or None

    def _chat_groq_langchain(
        self,
        system: str,
        user: str,
        response_format: dict[str, str] | None = None,
    ) -> str | None:
        """Call Groq through LangChain when available."""
        api_key = self.settings.groq_api_key
        if api_key is None:
            return None
        try:
            from langchain_groq import ChatGroq
        except ImportError:
            return None

        model_kwargs: dict[str, Any] = {}
        if response_format:
            model_kwargs["response_format"] = response_format
        model = ChatGroq(
            api_key=api_key.get_secret_value(),
            model=self.settings.llm_model,
            temperature=0,
            timeout=self.settings.llm_timeout_seconds,
            model_kwargs=model_kwargs,
        )
        response = model.invoke([SystemMessage(content=system), HumanMessage(content=user)])
        content = response.content
        return content if isinstance(content, str) else str(content)

    @traceable(
        run_type="llm",
        name="groq.chat.completions",
        metadata={"ls_provider": "groq"},
        process_inputs=_chat_inputs,
    )
    def _chat_groq_http(
        self,
        system: str,
        user: str,
        response_format: dict[str, str] | None = None,
    ) -> str | None:
        """Call the Groq OpenAI-compatible HTTP API as a fallback."""
        api_key = self.settings.groq_api_key
        if api_key is None:
            return None
        payload: dict[str, Any] = {
            "model": self.settings.llm_model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0,
        }
        if response_format:
            payload["response_format"] = response_format
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key.get_secret_value()}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=self.settings.llm_timeout_seconds,
        )
        response.raise_for_status()
        data = response.json()
        usage = data.get("usage") or {}
        _record_llm_run(
            self.settings.llm_model, usage.get("prompt_tokens"), usage.get("completion_tokens")
        )
        return data["choices"][0]["message"]["content"]

    @traceable(
        run_type="llm",
        name="huggingface.inference",
        metadata={"ls_provider": "huggingface"},
        process_inputs=_chat_inputs,
    )
    def _chat_huggingface(self, system: str, user: str) -> str | None:
        """Call the Hugging Face inference endpoint for simple text generation."""
        api_key = self.settings.huggingface_api_key
        if api_key is None:
            return None
        response = requests.post(
            f"https://api-inference.huggingface.co/models/{self.settings.model_question_answering}",
            headers={"Authorization": f"Bearer {api_key.get_secret_value()}"},
            json={"inputs": f"{system}\n\nUtilisateur: {user}", "parameters": {"temperature": 0.1}},
            timeout=self.settings.llm_timeout_seconds,
        )
        response.raise_for_status()
        _record_llm_run(self.settings.model_question_answering)
        data = response.json()
        if isinstance(data, list) and data and isinstance(data[0], dict):
            return data[0].get("generated_text")
        if isinstance(data, dict):
            return data.get("generated_text")
        return None
