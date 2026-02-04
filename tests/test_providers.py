"""
Tests for LLM Provider Module
=============================
"""

import os
import sys
import pytest
from unittest.mock import Mock, patch, MagicMock

# Add parent to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.providers.llm_provider import (
    LLMConfig,
    LLMResponse,
    ProviderType,
    LLMProviderFactory,
    GeminiProvider,
    GPTProvider,
    OllamaProvider,
    LMStudioProvider,
)


class TestLLMConfig:
    """Test LLMConfig dataclass."""
    
    def test_default_config(self):
        config = LLMConfig(provider=ProviderType.OLLAMA)
        assert config.provider == ProviderType.OLLAMA
        assert config.model == "default"
        assert config.temperature == 0.7
        assert config.max_tokens == 2048
    
    def test_custom_config(self):
        config = LLMConfig(
            provider=ProviderType.GPT,
            api_key="test-key",
            model="gpt-4",
            temperature=0.5,
            max_tokens=1024
        )
        assert config.provider == ProviderType.GPT
        assert config.api_key == "test-key"
        assert config.model == "gpt-4"
        assert config.temperature == 0.5
        assert config.max_tokens == 1024


class TestLLMResponse:
    """Test LLMResponse dataclass."""
    
    def test_successful_response(self):
        response = LLMResponse(
            content="Hello, world!",
            model="gpt-4",
            usage={"prompt_tokens": 10, "completion_tokens": 5},
            raw_response={},
            success=True
        )
        assert response.success is True
        assert response.content == "Hello, world!"
        assert response.error_message is None
    
    def test_failed_response(self):
        response = LLMResponse(
            content="",
            model="gpt-4",
            usage={},
            raw_response=None,
            success=False,
            error_message="API Error"
        )
        assert response.success is False
        assert response.error_message == "API Error"


class TestProviderType:
    """Test ProviderType enum."""
    
    def test_provider_values(self):
        assert ProviderType.GEMINI.value == "gemini"
        assert ProviderType.GPT.value == "gpt"
        assert ProviderType.OLLAMA.value == "ollama"
        assert ProviderType.LM_STUDIO.value == "lm_studio"
    
    def test_provider_from_string(self):
        assert ProviderType("gemini") == ProviderType.GEMINI
        assert ProviderType("gpt") == ProviderType.GPT
        assert ProviderType("ollama") == ProviderType.OLLAMA
        assert ProviderType("lm_studio") == ProviderType.LM_STUDIO


class TestLLMProviderFactory:
    """Test LLMProviderFactory."""
    
    def test_get_available_providers(self):
        providers = LLMProviderFactory.get_available_providers()
        assert "gemini" in providers
        assert "gpt" in providers
        assert "ollama" in providers
        assert "lm_studio" in providers
    
    @patch.dict(os.environ, {"LLM_PROVIDER": "ollama", "LLM_MODEL": "llama3.2"})
    def test_create_from_env(self):
        provider = LLMProviderFactory.create_from_env()
        assert isinstance(provider, OllamaProvider)
    
    def test_create_provider_ollama(self):
        config = LLMConfig(provider=ProviderType.OLLAMA, model="llama3.2")
        provider = LLMProviderFactory.create_provider(config)
        assert isinstance(provider, OllamaProvider)
    
    def test_create_provider_gemini(self):
        config = LLMConfig(
            provider=ProviderType.GEMINI,
            api_key="test-key",
            model="gemini-1.5-flash"
        )
        provider = LLMProviderFactory.create_provider(config)
        assert isinstance(provider, GeminiProvider)
    
    def test_create_provider_gpt(self):
        config = LLMConfig(
            provider=ProviderType.GPT,
            api_key="test-key",
            model="gpt-4"
        )
        provider = LLMProviderFactory.create_provider(config)
        assert isinstance(provider, GPTProvider)
    
    def test_create_provider_lm_studio(self):
        config = LLMConfig(
            provider=ProviderType.LM_STUDIO,
            base_url="http://localhost:1234/v1"
        )
        provider = LLMProviderFactory.create_provider(config)
        assert isinstance(provider, LMStudioProvider)


class TestOllamaProvider:
    """Test OllamaProvider."""
    
    def test_validation_default_url(self):
        config = LLMConfig(provider=ProviderType.OLLAMA)
        provider = OllamaProvider(config)
        assert provider.config.base_url == "http://localhost:11434"
    
    def test_validation_custom_url(self):
        config = LLMConfig(
            provider=ProviderType.OLLAMA,
            base_url="http://custom:11434"
        )
        provider = OllamaProvider(config)
        assert provider.config.base_url == "http://custom:11434"
    
    @patch('requests.post')
    def test_generate_success(self, mock_post):
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "response": "Test response",
            "prompt_eval_count": 10,
            "eval_count": 5
        }
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response
        
        config = LLMConfig(provider=ProviderType.OLLAMA, model="llama3.2")
        provider = OllamaProvider(config)
        response = provider.generate("Test prompt")
        
        assert response.success is True
        assert response.content == "Test response"
        assert response.usage["prompt_tokens"] == 10
        assert response.usage["completion_tokens"] == 5


class TestGeminiProvider:
    """Test GeminiProvider."""
    
    def test_validation_requires_api_key(self):
        config = LLMConfig(provider=ProviderType.GEMINI)
        with pytest.raises(ValueError):
            GeminiProvider(config)
    
    def test_validation_from_env(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}):
            config = LLMConfig(provider=ProviderType.GEMINI)
            provider = GeminiProvider(config)
            assert provider.config.api_key == "test-key"


class TestGPTProvider:
    """Test GPTProvider."""
    
    def test_validation_requires_api_key(self):
        config = LLMConfig(provider=ProviderType.GPT)
        with pytest.raises(ValueError):
            GPTProvider(config)
    
    def test_validation_from_env(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            config = LLMConfig(provider=ProviderType.GPT)
            provider = GPTProvider(config)
            assert provider.config.api_key == "test-key"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
