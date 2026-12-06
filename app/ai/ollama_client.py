"""Ollama HTTP client for local LLM inference."""

from __future__ import annotations

import json
import logging

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.ai.prompts import BRIEFING_PROMPT, SUMMARY_PROMPT
from app.ai.schemas import BriefingOutput, OllamaResponse
from app.core.config import get_settings
from app.schemas.schemas import AIInsightOutput

logger = logging.getLogger(__name__)


class OllamaClient:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.base_url = self.settings.ollama_base_url.rstrip("/")
        self.model = self.settings.ollama_model
        self.timeout = self.settings.ollama_timeout

    def is_available(self) -> bool:
        try:
            with httpx.Client(timeout=5.0) as client:
                r = client.get(f"{self.base_url}/api/tags")
                return r.status_code == 200
        except Exception:
            return False

    def _generate(self, prompt: str) -> str:
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.2},
        }
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(f"{self.base_url}/api/generate", json=payload)
            resp.raise_for_status()
            return OllamaResponse.model_validate(resp.json()).response

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def analyze_article(self, title: str, description: str) -> AIInsightOutput:
        prompt = SUMMARY_PROMPT.format(title=title, description=description or "")
        raw = self._generate(prompt)
        # Strip possible markdown fences
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        data = json.loads(raw)
        return AIInsightOutput.model_validate(data)

    def generate_briefing(self, announcements_text: str) -> BriefingOutput:
        prompt = BRIEFING_PROMPT.format(announcements=announcements_text)
        raw = self._generate(prompt)
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        return BriefingOutput.model_validate(json.loads(raw))
