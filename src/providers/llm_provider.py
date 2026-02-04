"""
LLM Provider Abstraction Layer
==============================
This module provides a unified interface for multiple LLM providers:
- Google Gemini (API)
- OpenAI GPT (API)
- Ollama (Local)
- LM Studio (Local)

The provider can be switched via configuration without changing the backend code.
"""

import os
import json
import logging
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any, Generator
from dataclasses import dataclass
from enum import Enum
import requests

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ProviderType(Enum):
    """Supported LLM provider types."""
    GEMINI = "gemini"
    GPT = "gpt"
    OLLAMA = "ollama"
    LM_STUDIO = "lm_studio"


@dataclass
class LLMResponse:
    """Standardized response from any LLM provider."""
    content: str
    model: str
    usage: Dict[str, int]
    raw_response: Any
    success: bool
    error_message: Optional[str] = None


@dataclass
class LLMConfig:
    """Configuration for LLM providers."""
    provider: ProviderType
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    model: str = "default"
    temperature: float = 0.7
    max_tokens: int = 2048
    timeout: int = 60


class BaseLLMProvider(ABC):
    """Abstract base class for all LLM providers."""

    def __init__(self, config: LLMConfig):
        self.config = config
        self._validate_config()

    @abstractmethod
    def _validate_config(self) -> None:
        """Validate provider-specific configuration."""
        pass

    @abstractmethod
    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> LLMResponse:
        """Generate a response from the LLM."""
        pass

    @abstractmethod
    def generate_stream(self, prompt: str, system_prompt: Optional[str] = None) -> Generator[str, None, None]:
        """Generate a streaming response from the LLM."""
        pass

    @abstractmethod
    def chat(self, messages: List[Dict[str, str]]) -> LLMResponse:
        """Generate a response from a conversation."""
        pass

    def health_check(self) -> bool:
        """Check if the provider is available and healthy."""
        try:
            response = self.generate("Hello", max_tokens=10)
            return response.success
        except Exception as e:
            logger.error(f"Health check failed for {self.config.provider}: {e}")
            return False


class GeminiProvider(BaseLLMProvider):
    """Google Gemini API provider."""

    def _validate_config(self) -> None:
        if not self.config.api_key:
            self.config.api_key = os.getenv("GEMINI_API_KEY")
        if not self.config.api_key:
            raise ValueError("Gemini API key is required. Set GEMINI_API_KEY environment variable.")
        if self.config.model == "default":
            self.config.model = "gemini-1.5-flash"

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> LLMResponse:
        """Generate response using Gemini API."""
        try:
            import google.generativeai as genai
            
            genai.configure(api_key=self.config.api_key)
            model = genai.GenerativeModel(self.config.model)
            
            # Build content with system prompt if provided
            if system_prompt:
                full_prompt = f"{system_prompt}\n\n{prompt}"
            else:
                full_prompt = prompt
            
            response = model.generate_content(
                full_prompt,
                generation_config={
                    "temperature": self.config.temperature,
                    "max_output_tokens": self.config.max_tokens,
                }
            )
            
            return LLMResponse(
                content=response.text,
                model=self.config.model,
                usage={"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
                raw_response=response,
                success=True
            )
        except Exception as e:
            logger.error(f"Gemini generation failed: {e}")
            return LLMResponse(
                content="",
                model=self.config.model,
                usage={},
                raw_response=None,
                success=False,
                error_message=str(e)
            )

    def generate_stream(self, prompt: str, system_prompt: Optional[str] = None) -> Generator[str, None, None]:
        """Generate streaming response using Gemini API."""
        try:
            import google.generativeai as genai
            
            genai.configure(api_key=self.config.api_key)
            model = genai.GenerativeModel(self.config.model)
            
            if system_prompt:
                full_prompt = f"{system_prompt}\n\n{prompt}"
            else:
                full_prompt = prompt
            
            response = model.generate_content(
                full_prompt,
                generation_config={
                    "temperature": self.config.temperature,
                    "max_output_tokens": self.config.max_tokens,
                },
                stream=True
            )
            
            for chunk in response:
                if chunk.text:
                    yield chunk.text
        except Exception as e:
            logger.error(f"Gemini streaming failed: {e}")
            yield f"Error: {str(e)}"

    def chat(self, messages: List[Dict[str, str]]) -> LLMResponse:
        """Chat using Gemini API."""
        try:
            import google.generativeai as genai
            
            genai.configure(api_key=self.config.api_key)
            model = genai.GenerativeModel(self.config.model)
            
            chat = model.start_chat(history=[])
            
            for msg in messages[:-1]:
                if msg["role"] == "user":
                    chat.send_message(msg["content"])
            
            response = chat.send_message(messages[-1]["content"])
            
            return LLMResponse(
                content=response.text,
                model=self.config.model,
                usage={"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
                raw_response=response,
                success=True
            )
        except Exception as e:
            logger.error(f"Gemini chat failed: {e}")
            return LLMResponse(
                content="",
                model=self.config.model,
                usage={},
                raw_response=None,
                success=False,
                error_message=str(e)
            )


class GPTProvider(BaseLLMProvider):
    """OpenAI GPT API provider."""

    def _validate_config(self) -> None:
        if not self.config.api_key:
            self.config.api_key = os.getenv("OPENAI_API_KEY")
        if not self.config.api_key:
            raise ValueError("OpenAI API key is required. Set OPENAI_API_KEY environment variable.")
        if self.config.model == "default":
            self.config.model = "gpt-4o-mini"

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> LLMResponse:
        """Generate response using OpenAI API."""
        try:
            from openai import OpenAI
            
            client = OpenAI(api_key=self.config.api_key)
            
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            
            response = client.chat.completions.create(
                model=self.config.model,
                messages=messages,
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens,
                timeout=self.config.timeout
            )
            
            return LLMResponse(
                content=response.choices[0].message.content,
                model=response.model,
                usage={
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                },
                raw_response=response,
                success=True
            )
        except Exception as e:
            logger.error(f"GPT generation failed: {e}")
            return LLMResponse(
                content="",
                model=self.config.model,
                usage={},
                raw_response=None,
                success=False,
                error_message=str(e)
            )

    def generate_stream(self, prompt: str, system_prompt: Optional[str] = None) -> Generator[str, None, None]:
        """Generate streaming response using OpenAI API."""
        try:
            from openai import OpenAI
            
            client = OpenAI(api_key=self.config.api_key)
            
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            
            response = client.chat.completions.create(
                model=self.config.model,
                messages=messages,
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens,
                stream=True,
                timeout=self.config.timeout
            )
            
            for chunk in response:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            logger.error(f"GPT streaming failed: {e}")
            yield f"Error: {str(e)}"

    def chat(self, messages: List[Dict[str, str]]) -> LLMResponse:
        """Chat using OpenAI API."""
        try:
            from openai import OpenAI
            
            client = OpenAI(api_key=self.config.api_key)
            
            response = client.chat.completions.create(
                model=self.config.model,
                messages=messages,
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens,
                timeout=self.config.timeout
            )
            
            return LLMResponse(
                content=response.choices[0].message.content,
                model=response.model,
                usage={
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                },
                raw_response=response,
                success=True
            )
        except Exception as e:
            logger.error(f"GPT chat failed: {e}")
            return LLMResponse(
                content="",
                model=self.config.model,
                usage={},
                raw_response=None,
                success=False,
                error_message=str(e)
            )


class OllamaProvider(BaseLLMProvider):
    """Ollama local LLM provider."""

    def _validate_config(self) -> None:
        if not self.config.base_url:
            self.config.base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        if self.config.model == "default":
            self.config.model = "llama3.2"

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> LLMResponse:
        """Generate response using Ollama API."""
        try:
            url = f"{self.config.base_url}/api/generate"
            
            payload = {
                "model": self.config.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": self.config.temperature,
                    "num_predict": self.config.max_tokens
                }
            }
            
            if system_prompt:
                payload["system"] = system_prompt
            
            response = requests.post(url, json=payload, timeout=self.config.timeout)
            response.raise_for_status()
            data = response.json()
            
            return LLMResponse(
                content=data.get("response", ""),
                model=self.config.model,
                usage={
                    "prompt_tokens": data.get("prompt_eval_count", 0),
                    "completion_tokens": data.get("eval_count", 0),
                    "total_tokens": data.get("prompt_eval_count", 0) + data.get("eval_count", 0)
                },
                raw_response=data,
                success=True
            )
        except Exception as e:
            logger.error(f"Ollama generation failed: {e}")
            return LLMResponse(
                content="",
                model=self.config.model,
                usage={},
                raw_response=None,
                success=False,
                error_message=str(e)
            )

    def generate_stream(self, prompt: str, system_prompt: Optional[str] = None) -> Generator[str, None, None]:
        """Generate streaming response using Ollama API."""
        try:
            url = f"{self.config.base_url}/api/generate"
            
            payload = {
                "model": self.config.model,
                "prompt": prompt,
                "stream": True,
                "options": {
                    "temperature": self.config.temperature,
                    "num_predict": self.config.max_tokens
                }
            }
            
            if system_prompt:
                payload["system"] = system_prompt
            
            response = requests.post(url, json=payload, stream=True, timeout=self.config.timeout)
            response.raise_for_status()
            
            for line in response.iter_lines():
                if line:
                    data = json.loads(line)
                    if "response" in data:
                        yield data["response"]
        except Exception as e:
            logger.error(f"Ollama streaming failed: {e}")
            yield f"Error: {str(e)}"

    def chat(self, messages: List[Dict[str, str]]) -> LLMResponse:
        """Chat using Ollama API."""
        try:
            url = f"{self.config.base_url}/api/chat"
            
            payload = {
                "model": self.config.model,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": self.config.temperature,
                    "num_predict": self.config.max_tokens
                }
            }
            
            response = requests.post(url, json=payload, timeout=self.config.timeout)
            response.raise_for_status()
            data = response.json()
            
            return LLMResponse(
                content=data.get("message", {}).get("content", ""),
                model=self.config.model,
                usage={
                    "prompt_tokens": data.get("prompt_eval_count", 0),
                    "completion_tokens": data.get("eval_count", 0),
                    "total_tokens": data.get("prompt_eval_count", 0) + data.get("eval_count", 0)
                },
                raw_response=data,
                success=True
            )
        except Exception as e:
            logger.error(f"Ollama chat failed: {e}")
            return LLMResponse(
                content="",
                model=self.config.model,
                usage={},
                raw_response=None,
                success=False,
                error_message=str(e)
            )


class LMStudioProvider(BaseLLMProvider):
    """LM Studio local LLM provider (OpenAI-compatible API)."""

    def _validate_config(self) -> None:
        if not self.config.base_url:
            self.config.base_url = os.getenv("LM_STUDIO_BASE_URL", "http://localhost:1234/v1")
        if self.config.model == "default":
            self.config.model = "local-model"

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> LLMResponse:
        """Generate response using LM Studio API."""
        try:
            url = f"{self.config.base_url}/chat/completions"
            
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            
            payload = {
                "model": self.config.model,
                "messages": messages,
                "temperature": self.config.temperature,
                "max_tokens": self.config.max_tokens,
                "stream": False
            }
            
            response = requests.post(url, json=payload, timeout=self.config.timeout)
            response.raise_for_status()
            data = response.json()
            
            return LLMResponse(
                content=data["choices"][0]["message"]["content"],
                model=data.get("model", self.config.model),
                usage=data.get("usage", {}),
                raw_response=data,
                success=True
            )
        except Exception as e:
            logger.error(f"LM Studio generation failed: {e}")
            return LLMResponse(
                content="",
                model=self.config.model,
                usage={},
                raw_response=None,
                success=False,
                error_message=str(e)
            )

    def generate_stream(self, prompt: str, system_prompt: Optional[str] = None) -> Generator[str, None, None]:
        """Generate streaming response using LM Studio API."""
        try:
            url = f"{self.config.base_url}/chat/completions"
            
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            
            payload = {
                "model": self.config.model,
                "messages": messages,
                "temperature": self.config.temperature,
                "max_tokens": self.config.max_tokens,
                "stream": True
            }
            
            response = requests.post(url, json=payload, stream=True, timeout=self.config.timeout)
            response.raise_for_status()
            
            for line in response.iter_lines():
                if line:
                    line = line.decode('utf-8')
                    if line.startswith('data: '):
                        data_str = line[6:]
                        if data_str == '[DONE]':
                            break
                        try:
                            data = json.loads(data_str)
                            if "choices" in data and data["choices"]:
                                delta = data["choices"][0].get("delta", {})
                                if "content" in delta:
                                    yield delta["content"]
                        except json.JSONDecodeError:
                            continue
        except Exception as e:
            logger.error(f"LM Studio streaming failed: {e}")
            yield f"Error: {str(e)}"

    def chat(self, messages: List[Dict[str, str]]) -> LLMResponse:
        """Chat using LM Studio API."""
        try:
            url = f"{self.config.base_url}/chat/completions"
            
            payload = {
                "model": self.config.model,
                "messages": messages,
                "temperature": self.config.temperature,
                "max_tokens": self.config.max_tokens,
                "stream": False
            }
            
            response = requests.post(url, json=payload, timeout=self.config.timeout)
            response.raise_for_status()
            data = response.json()
            
            return LLMResponse(
                content=data["choices"][0]["message"]["content"],
                model=data.get("model", self.config.model),
                usage=data.get("usage", {}),
                raw_response=data,
                success=True
            )
        except Exception as e:
            logger.error(f"LM Studio chat failed: {e}")
            return LLMResponse(
                content="",
                model=self.config.model,
                usage={},
                raw_response=None,
                success=False,
                error_message=str(e)
            )


class LLMProviderFactory:
    """Factory for creating LLM providers based on configuration."""

    _providers = {
        ProviderType.GEMINI: GeminiProvider,
        ProviderType.GPT: GPTProvider,
        ProviderType.OLLAMA: OllamaProvider,
        ProviderType.LM_STUDIO: LMStudioProvider,
    }

    @classmethod
    def create_provider(cls, config: LLMConfig) -> BaseLLMProvider:
        """Create and return the appropriate LLM provider."""
        provider_class = cls._providers.get(config.provider)
        if not provider_class:
            raise ValueError(f"Unsupported provider: {config.provider}")
        return provider_class(config)

    @classmethod
    def create_from_env(cls) -> BaseLLMProvider:
        """Create provider from environment variables."""
        provider_str = os.getenv("LLM_PROVIDER", "ollama").lower()
        
        try:
            provider_type = ProviderType(provider_str)
        except ValueError:
            raise ValueError(f"Invalid LLM_PROVIDER: {provider_str}. "
                           f"Choose from: {[p.value for p in ProviderType]}")
        
        config = LLMConfig(
            provider=provider_type,
            api_key=os.getenv(f"{provider_type.value.upper()}_API_KEY"),
            base_url=os.getenv(f"{provider_type.value.upper()}_BASE_URL"),
            model=os.getenv("LLM_MODEL", "default"),
            temperature=float(os.getenv("LLM_TEMPERATURE", "0.7")),
            max_tokens=int(os.getenv("LLM_MAX_TOKENS", "2048"))
        )
        
        return cls.create_provider(config)

    @classmethod
    def get_available_providers(cls) -> List[str]:
        """Get list of available provider names."""
        return [p.value for p in ProviderType]


# Convenience function for quick LLM access
def get_llm(provider: Optional[str] = None, **kwargs) -> BaseLLMProvider:
    """
    Get an LLM provider instance.
    
    Args:
        provider: Provider name (gemini, gpt, ollama, lm_studio)
        **kwargs: Additional configuration options
    
    Returns:
        Configured LLM provider instance
    """
    if provider:
        provider_type = ProviderType(provider.lower())
    else:
        provider_type = ProviderType(os.getenv("LLM_PROVIDER", "ollama").lower())
    
    config = LLMConfig(
        provider=provider_type,
        api_key=kwargs.get("api_key") or os.getenv(f"{provider_type.value.upper()}_API_KEY"),
        base_url=kwargs.get("base_url") or os.getenv(f"{provider_type.value.upper()}_BASE_URL"),
        model=kwargs.get("model", os.getenv("LLM_MODEL", "default")),
        temperature=kwargs.get("temperature", float(os.getenv("LLM_TEMPERATURE", "0.7"))),
        max_tokens=kwargs.get("max_tokens", int(os.getenv("LLM_MAX_TOKENS", "2048"))),
        timeout=kwargs.get("timeout", int(os.getenv("LLM_TIMEOUT", "60")))
    )
    
    return LLMProviderFactory.create_provider(config)


if __name__ == "__main__":
    # Test the providers
    print("Testing LLM Provider Abstraction Layer")
    print("=" * 50)
    
    # Test Ollama (default local provider)
    try:
        print("\n1. Testing Ollama Provider")
        llm = get_llm("ollama", model="llama3.2")
        response = llm.generate("What is 2+2? Answer in one word.")
        print(f"Success: {response.success}")
        print(f"Response: {response.content}")
    except Exception as e:
        print(f"Ollama test failed: {e}")
    
    print("\n2. Available Providers:")
    for p in LLMProviderFactory.get_available_providers():
        print(f"   - {p}")
