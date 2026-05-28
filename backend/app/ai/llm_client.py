"""Google Generative AI LLM client with caching and retry logic."""
from __future__ import annotations

import asyncio
import hashlib
import json
from typing import Any

import google.generativeai as genai
import redis.asyncio as aioredis
import structlog
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from google.api_core.exceptions import ResourceExhausted, ServiceUnavailable

from app.config import settings

log = structlog.get_logger(__name__)


class LLMClient:
    """Wrapper around google-generativeai SDK with Redis caching and retry logic."""

    def __init__(self, redis_client: aioredis.Redis | None = None) -> None:
        self._redis = redis_client
        genai.configure(api_key=settings.GEMINI_API_KEY)
        self._model = genai.GenerativeModel(
            model_name=settings.GEMINI_MODEL,
            generation_config=genai.types.GenerationConfig(
                temperature=settings.OPENAI_TEMPERATURE,
                max_output_tokens=settings.OPENAI_MAX_TOKENS,
            ),
        )

    def _cache_key(self, prompt_hash: str) -> str:
        return f"llm_cache:{prompt_hash}"

    def _hash_prompt(self, system: str, human: str) -> str:
        content = json.dumps({"system": system, "human": human}, sort_keys=True)
        return hashlib.sha256(content.encode()).hexdigest()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        retry=retry_if_exception_type((ResourceExhausted, ServiceUnavailable)),
        reraise=True,
    )
    async def generate(
        self,
        system_prompt: str,
        human_prompt: str,
        use_cache: bool = True,
        cache_ttl: int | None = None,
    ) -> str:
        """Generate a response from the LLM with optional Redis caching."""
        if use_cache and self._redis:
            cache_key = self._cache_key(self._hash_prompt(system_prompt, human_prompt))
            cached = await self._redis.get(cache_key)
            if cached:
                log.debug("llm_cache_hit", key=cache_key)
                return cached

        # Combine system + human into a single prompt (Gemini REST format)
        full_prompt = f"{system_prompt}\n\n---\n\n{human_prompt}"

        log.info("llm_request_started", model=settings.GEMINI_MODEL)
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None, self._model.generate_content, full_prompt
        )
        result = response.text

        if use_cache and self._redis:
            ttl = cache_ttl or settings.REDIS_CACHE_TTL_SECONDS
            await self._redis.setex(cache_key, ttl, result)
            log.debug("llm_response_cached", key=cache_key, ttl=ttl)

        log.info("llm_request_completed", response_length=len(result))
        return result

    async def generate_structured(
        self,
        system_prompt: str,
        human_prompt: str,
        use_cache: bool = True,
    ) -> dict[str, Any]:
        """Generate a JSON-structured response from the LLM."""
        result = await self.generate(system_prompt, human_prompt, use_cache=use_cache)
        # Extract JSON from markdown code blocks if present
        cleaned = result.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        if cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as exc:
            log.error("llm_json_parse_error", error=str(exc), response=cleaned[:200])
            raise ValueError(f"LLM returned non-JSON response: {str(exc)}") from exc
