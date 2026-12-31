"""LLM provider abstraction and implementations"""
from __future__ import annotations

import abc
import json
import logging
import os
from typing import Any, AsyncIterator, Optional

import httpx
from pydantic import BaseModel

from app_config import get_config

logger = logging.getLogger(__name__)


class LLMProvider(abc.ABC):
    """Abstract base class for LLM providers."""
    
    @abc.abstractmethod
    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.4,
        max_tokens: int = 4096,
        **kwargs,
    ) -> str:
        """Generate text completion."""
        pass
    
    @abc.abstractmethod
    async def generate_json(
        self,
        prompt: str,
        schema: dict,
        system_prompt: str | None = None,
        temperature: float = 0.4,
        max_tokens: int = 4096,
        **kwargs,
    ) -> dict:
        """Generate structured JSON output."""
        pass
    
    @abc.abstractmethod
    async def stream(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.4,
        max_tokens: int = 4096,
        **kwargs,
    ) -> AsyncIterator[str]:
        """Stream text completion."""
        pass
    
    @property
    @abc.abstractmethod
    def name(self) -> str:
        """Provider name."""
        pass
    
    @property
    @abc.abstractmethod
    def model(self) -> str:
        """Model identifier."""
        pass


class OpenRouterLLM(LLMProvider):
    """OpenRouter LLM provider (multi-provider access)."""
    
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str | None = None,
    ):
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY")
        self.base_url = base_url or "https://openrouter.ai/api/v1"
        self._model = model or get_config().ai.scoring_model
        self._client: httpx.AsyncClient | None = None
        
        if not self.api_key:
            raise ValueError("OpenRouter API key not configured")
    
    @property
    def name(self) -> str:
        return "openrouter"
    
    @property
    def model(self) -> str:
        return self._model
    
    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "HTTP-Referer": "https://clipforge.ai",
                    "X-Title": "ClipForge AI",
                    "Content-Type": "application/json",
                },
                timeout=120.0,
            )
        return self._client
    
    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.4,
        max_tokens: int = 4096,
        **kwargs,
    ) -> str:
        client = await self._get_client()
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        response = await client.post(
            "/chat/completions",
            json={
                "model": self._model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                **kwargs,
            },
        )
        response.raise_for_status()
        result = response.json()
        
        return result["choices"][0]["message"]["content"]
    
    async def generate_json(
        self,
        prompt: str,
        schema: dict,
        system_prompt: str | None = None,
        temperature: float = 0.4,
        max_tokens: int = 4096,
        **kwargs,
    ) -> dict:
        # Add JSON schema instruction to prompt
        schema_prompt = f"""{prompt}

IMPORTANT: Respond ONLY with valid JSON matching this schema:
{json.dumps(schema, indent=2)}

Do not include any explanation, markdown formatting, or additional text. Just the JSON."""
        
        # Use lower temperature for structured output
        response_text = await self.generate(
            schema_prompt,
            system_prompt=system_prompt,
            temperature=min(temperature, 0.1),
            max_tokens=max_tokens,
            **kwargs,
        )
        
        # Parse JSON from response
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            # Try to extract JSON from response
            start = response_text.find("{")
            end = response_text.rfind("}") + 1
            if start >= 0 and end > start:
                try:
                    return json.loads(response_text[start:end])
                except json.JSONDecodeError:
                    pass
            raise ValueError(f"Failed to parse JSON from response: {response_text[:200]}")
    
    async def stream(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.4,
        max_tokens: int = 4096,
        **kwargs,
    ) -> AsyncIterator[str]:
        client = await self._get_client()
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        async with client.stream(
            "POST",
            "/chat/completions",
            json={
                "model": self._model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": True,
                **kwargs,
            },
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data = line[6:]
                    if data == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data)
                        content = chunk["choices"][0]["delta"].get("content")
                        if content:
                            yield content
                    except json.JSONDecodeError:
                        continue
    
    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None


class OpenAILLM(LLMProvider):
    """OpenAI LLM provider."""
    
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str | None = None,
    ):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.base_url = base_url or "https://api.openai.com/v1"
        self._model = model or "gpt-4o"
        self._client: httpx.AsyncClient | None = None
        
        if not self.api_key:
            raise ValueError("OpenAI API key not configured")
    
    @property
    def name(self) -> str:
        return "openai"
    
    @property
    def model(self) -> str:
        return self._model
    
    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                timeout=120.0,
            )
        return self._client
    
    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.4,
        max_tokens: int = 4096,
        **kwargs,
    ) -> str:
        client = await self._get_client()
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        response = await client.post(
            "/chat/completions",
            json={
                "model": self._model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                **kwargs,
            },
        )
        response.raise_for_status()
        result = response.json()
        
        return result["choices"][0]["message"]["content"]
    
    async def generate_json(
        self,
        prompt: str,
        schema: dict,
        system_prompt: str | None = None,
        temperature: float = 0.4,
        max_tokens: int = 4096,
        **kwargs,
    ) -> dict:
        # Use OpenAI's response_format for structured output
        client = await self._get_client()
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        response = await client.post(
            "/chat/completions",
            json={
                "model": self._model,
                "messages": messages,
                "temperature": min(temperature, 0.1),
                "max_tokens": max_tokens,
                "response_format": {"type": "json_object"},
                **kwargs,
            },
        )
        response.raise_for_status()
        result = response.json()
        
        content = result["choices"][0]["message"]["content"]
        return json.loads(content)
    
    async def stream(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.4,
        max_tokens: int = 4096,
        **kwargs,
    ) -> AsyncIterator[str]:
        client = await self._get_client()
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        async with client.stream(
            "POST",
            "/chat/completions",
            json={
                "model": self._model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": True,
                **kwargs,
            },
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data = line[6:]
                    if data == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data)
                        content = chunk["choices"][0]["delta"].get("content")
                        if content:
                            yield content
                    except json.JSONDecodeError:
                        continue
    
    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None


class AnthropicLLM(LLMProvider):
    """Anthropic Claude LLM provider."""
    
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str | None = None,
    ):
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        self.base_url = base_url or "https://api.anthropic.com/v1"
        self._model = model or "claude-3-5-sonnet-20241022"
        self._client: httpx.AsyncClient | None = None
        
        if not self.api_key:
            raise ValueError("Anthropic API key not configured")
    
    @property
    def name(self) -> str:
        return "anthropic"
    
    @property
    def model(self) -> str:
        return self._model
    
    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                },
                timeout=120.0,
            )
        return self._client
    
    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.4,
        max_tokens: int = 4096,
        **kwargs,
    ) -> str:
        client = await self._get_client()
        
        messages = [{"role": "user", "content": prompt}]
        
        response = await client.post(
            "/messages",
            json={
                "model": self._model,
                "messages": messages,
                "system": system_prompt,
                "temperature": temperature,
                "max_tokens": max_tokens,
                **kwargs,
            },
        )
        response.raise_for_status()
        result = response.json()
        
        return result["content"][0]["text"]
    
    async def generate_json(
        self,
        prompt: str,
        schema: dict,
        system_prompt: str | None = None,
        temperature: float = 0.4,
        max_tokens: int = 4096,
        **kwargs,
    ) -> dict:
        schema_prompt = f"""{prompt}

IMPORTANT: Respond ONLY with valid JSON matching this schema:
{json.dumps(schema, indent=2)}

Do not include any explanation, markdown formatting, or additional text. Just the JSON."""
        
        response_text = await self.generate(
            schema_prompt,
            system_prompt=system_prompt,
            temperature=min(temperature, 0.1),
            max_tokens=max_tokens,
            **kwargs,
        )
        
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            start = response_text.find("{")
            end = response_text.rfind("}") + 1
            if start >= 0 and end > start:
                try:
                    return json.loads(response_text[start:end])
                except json.JSONDecodeError:
                    pass
            raise ValueError(f"Failed to parse JSON from response: {response_text[:200]}")
    
    async def stream(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.4,
        max_tokens: int = 4096,
        **kwargs,
    ) -> AsyncIterator[str]:
        client = await self._get_client()
        
        messages = [{"role": "user", "content": prompt}]
        
        async with client.stream(
            "POST",
            "/messages",
            json={
                "model": self._model,
                "messages": messages,
                "system": system_prompt,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": True,
                **kwargs,
            },
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data = line[6:]
                    try:
                        chunk = json.loads(data)
                        if chunk.get("type") == "content_block_delta":
                            content = chunk["delta"].get("text")
                            if content:
                                yield content
                    except json.JSONDecodeError:
                        continue
    
    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None


class NemotronLLM(LLMProvider):
    """NVIDIA Nemotron LLM provider (via NVIDIA API)."""
    
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str | None = None,
    ):
        self.api_key = api_key or os.getenv("NVIDIA_API_KEY")
        # Try multiple possible endpoints for Nemotron models
        self.base_url = base_url or "https://integrate.api.nvidia.com/v1"
        self._model = model or get_config().ai.scoring_model
        self._client: httpx.AsyncClient | None = None
        
        if not self.api_key:
            raise ValueError("NVIDIA API key not configured")


class OllamaNemotronLLM(LLMProvider):
    """Local Nemotron LLM provider via Ollama."""
    
    def __init__(
        self,
        model: str | None = None,
        base_url: str | None = None,
    ):
        self.base_url = base_url or "http://localhost:11434"
        self._model = model or "nemotron3-ultra"  # Default Ollama model name
        self._client: httpx.AsyncClient | None = None
    
    @property
    def name(self) -> str:
        return "ollama-nemotron"
    
    @property
    def model(self) -> str:
        return self._model
    
    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers={"Content-Type": "application/json"},
                timeout=300.0,  # Longer timeout for local inference
            )
        return self._client
    
    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.4,
        max_tokens: int = 4096,
        **kwargs,
    ) -> str:
        client = await self._get_client()
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        response = await client.post(
            "/api/chat",
            json={
                "model": self._model,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens,
                },
                **kwargs,
            },
        )
        response.raise_for_status()
        result = response.json()
        
        return result["message"]["content"]
    
    async def generate_json(
        self,
        prompt: str,
        schema: dict,
        system_prompt: str | None = None,
        temperature: float = 0.4,
        max_tokens: int = 4096,
        **kwargs,
    ) -> dict:
        # Add JSON schema instruction to prompt
        schema_prompt = f"""{prompt}

IMPORTANT: Respond ONLY with valid JSON matching this schema:
{json.dumps(schema, indent=2)}

Do not include any explanation, markdown formatting, or additional text. Just the JSON."""
        
        # Use lower temperature for structured output
        response_text = await self.generate(
            schema_prompt,
            system_prompt=system_prompt,
            temperature=min(temperature, 0.1),
            max_tokens=max_tokens,
            **kwargs,
        )
        
        # Parse JSON from response
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            # Try to extract JSON from response
            start = response_text.find("{")
            end = response_text.rfind("}") + 1
            if start >= 0 and end > start:
                try:
                    return json.loads(response_text[start:end])
                except json.JSONDecodeError:
                    pass
            raise ValueError(f"Failed to parse JSON from response: {response_text[:200]}")
    
    async def stream(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.4,
        max_tokens: int = 4096,
        **kwargs,
    ) -> AsyncIterator[str]:
        client = await self._get_client()
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        async with client.stream(
            "POST",
            "/api/chat",
            json={
                "model": self._model,
                "messages": messages,
                "stream": True,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens,
                },
                **kwargs,
            },
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line:
                    try:
                        chunk = json.loads(line)
                        content = chunk.get("message", {}).get("content")
                        if content:
                            yield content
                    except json.JSONDecodeError:
                        continue
    
    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None
    
    @property
    def name(self) -> str:
        return "nemotron"
    
    @property
    def model(self) -> str:
        return self._model
    
    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                timeout=120.0,
            )
        return self._client
    
    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.4,
        max_tokens: int = 4096,
        **kwargs,
    ) -> str:
        client = await self._get_client()
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        response = await client.post(
            "/chat/completions",
            json={
                "model": self._model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                **kwargs,
            },
        )
        response.raise_for_status()
        result = response.json()
        
        return result["choices"][0]["message"]["content"]
    
    async def generate_json(
        self,
        prompt: str,
        schema: dict,
        system_prompt: str | None = None,
        temperature: float = 0.4,
        max_tokens: int = 4096,
        **kwargs,
    ) -> dict:
        # Add JSON schema instruction to prompt
        schema_prompt = f"""{prompt}

IMPORTANT: Respond ONLY with valid JSON matching this schema:
{json.dumps(schema, indent=2)}

Do not include any explanation, markdown formatting, or additional text. Just the JSON."""
        
        # Use lower temperature for structured output
        response_text = await self.generate(
            schema_prompt,
            system_prompt=system_prompt,
            temperature=min(temperature, 0.1),
            max_tokens=max_tokens,
            **kwargs,
        )
        
        # Parse JSON from response
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            # Try to extract JSON from response
            start = response_text.find("{")
            end = response_text.rfind("}") + 1
            if start >= 0 and end > start:
                try:
                    return json.loads(response_text[start:end])
                except json.JSONDecodeError:
                    pass
            raise ValueError(f"Failed to parse JSON from response: {response_text[:200]}")
    
    async def stream(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.4,
        max_tokens: int = 4096,
        **kwargs,
    ) -> AsyncIterator[str]:
        client = await self._get_client()
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        async with client.stream(
            "POST",
            "/chat/completions",
            json={
                "model": self._model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": True,
                **kwargs,
            },
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data = line[6:]
                    if data == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data)
                        content = chunk["choices"][0]["delta"].get("content")
                        if content:
                            yield content
                    except json.JSONDecodeError:
                        continue
    
    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None


def get_llm_provider(provider: str | None = None, model: str | None = None) -> LLMProvider:
    """Factory function to get LLM provider."""
    config = get_config()
    provider = provider or config.ai.llm_provider
    
    if provider == "openrouter":
        return OpenRouterLLM(model=model)
    elif provider == "openai":
        return OpenAILLM(model=model)
    elif provider == "anthropic":
        return AnthropicLLM(model=model)
    elif provider == "nemotron":
        return NemotronLLM(model=model)
    elif provider == "ollama":
        return OllamaNemotronLLM(model=model)
    else:
        raise ValueError(f"Unknown LLM provider: {provider}")