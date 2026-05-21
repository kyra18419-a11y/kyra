"""LLM Service using LiteLLM for multi-provider support."""

import os
import time
from typing import Any, Dict, List, Optional, AsyncIterator
from dataclasses import dataclass

import litellm
from litellm import acompletion, completion
from litellm.exceptions import AuthenticationError, RateLimitError, APIConnectionError

from kyra.server.config import settings, get_available_models, get_models_by_provider


# Disable LiteLLM telemetry
litellm.telemetry = False
litellm.drop_params = True  # Drop unsupported params instead of erroring
#litellm._turn_on_debug()

# Register custom/new OpenRouter models that aren't in LiteLLM's database yet
# This allows them to work without "model isn't mapped" errors
# Pricing: cost per token (not per 1K tokens) — sourced from OpenRouter API May 2026
CUSTOM_MODEL_COSTS = {
    # OpenAI via OpenRouter
    "openrouter/openai/gpt-5.5-pro": {
        "max_tokens": 1050000,
        "max_input_tokens": 1050000,
        "max_output_tokens": 128000,
        "input_cost_per_token": 0.00003,      # $30/1M input
        "output_cost_per_token": 0.00018,     # $180/1M output
        "litellm_provider": "openrouter",
        "mode": "chat",
    },
    "openrouter/openai/gpt-5.5": {
        "max_tokens": 1050000,
        "max_input_tokens": 1050000,
        "max_output_tokens": 128000,
        "input_cost_per_token": 0.000005,     # $5/1M input
        "output_cost_per_token": 0.00003,     # $30/1M output
        "litellm_provider": "openrouter",
        "mode": "chat",
    },
    "openrouter/openai/gpt-5.4-pro": {
        "max_tokens": 1050000,
        "max_input_tokens": 1050000,
        "max_output_tokens": 128000,
        "input_cost_per_token": 0.00003,      # $30/1M input
        "output_cost_per_token": 0.00018,     # $180/1M output
        "litellm_provider": "openrouter",
        "mode": "chat",
    },
    "openrouter/openai/gpt-5.4": {
        "max_tokens": 1050000,
        "max_input_tokens": 1050000,
        "max_output_tokens": 128000,
        "input_cost_per_token": 0.0000025,    # $2.50/1M input
        "output_cost_per_token": 0.000015,    # $15/1M output
        "litellm_provider": "openrouter",
        "mode": "chat",
    },
    "openrouter/openai/gpt-5.4-mini": {
        "max_tokens": 400000,
        "max_input_tokens": 400000,
        "max_output_tokens": 128000,
        "input_cost_per_token": 0.00000075,   # $0.75/1M input
        "output_cost_per_token": 0.0000045,   # $4.50/1M output
        "litellm_provider": "openrouter",
        "mode": "chat",
    },
    "openrouter/openai/gpt-5.4-nano": {
        "max_tokens": 400000,
        "max_input_tokens": 400000,
        "max_output_tokens": 128000,
        "input_cost_per_token": 0.0000002,    # $0.20/1M input
        "output_cost_per_token": 0.00000125,  # $1.25/1M output
        "litellm_provider": "openrouter",
        "mode": "chat",
    },
    "openrouter/openai/gpt-5.3-codex": {
        "max_tokens": 400000,
        "max_input_tokens": 400000,
        "max_output_tokens": 128000,
        "input_cost_per_token": 0.00000175,   # $1.75/1M input
        "output_cost_per_token": 0.000014,    # $14/1M output
        "litellm_provider": "openrouter",
        "mode": "chat",
    },
    # Anthropic via OpenRouter
    "openrouter/anthropic/claude-opus-4.7": {
        "max_tokens": 1000000,
        "max_input_tokens": 1000000,
        "max_output_tokens": 128000,
        "input_cost_per_token": 0.000005,     # $5/1M input
        "output_cost_per_token": 0.000025,    # $25/1M output
        "litellm_provider": "openrouter",
        "mode": "chat",
        "supports_vision": True,
    },
    "openrouter/anthropic/claude-opus-4.6": {
        "max_tokens": 1000000,
        "max_input_tokens": 1000000,
        "max_output_tokens": 128000,
        "input_cost_per_token": 0.000005,     # $5/1M input
        "output_cost_per_token": 0.000025,    # $25/1M output
        "litellm_provider": "openrouter",
        "mode": "chat",
        "supports_vision": True,
    },
    "openrouter/anthropic/claude-sonnet-4.6": {
        "max_tokens": 1000000,
        "max_input_tokens": 1000000,
        "max_output_tokens": 128000,
        "input_cost_per_token": 0.000003,     # $3/1M input
        "output_cost_per_token": 0.000015,    # $15/1M output
        "litellm_provider": "openrouter",
        "mode": "chat",
        "supports_vision": True,
    },
    "openrouter/anthropic/claude-sonnet-4.5": {
        "max_tokens": 1000000,
        "max_input_tokens": 1000000,
        "max_output_tokens": 64000,
        "input_cost_per_token": 0.000003,     # $3/1M input
        "output_cost_per_token": 0.000015,    # $15/1M output
        "litellm_provider": "openrouter",
        "mode": "chat",
        "supports_vision": True,
    },
    "openrouter/anthropic/claude-haiku-4.5": {
        "max_tokens": 200000,
        "max_input_tokens": 200000,
        "max_output_tokens": 64000,
        "input_cost_per_token": 0.000001,     # $1/1M input
        "output_cost_per_token": 0.000005,    # $5/1M output
        "litellm_provider": "openrouter",
        "mode": "chat",
        "supports_vision": True,
    },
    # Google via OpenRouter
    "openrouter/google/gemini-3.5-flash": {
        "max_tokens": 1048576,
        "max_input_tokens": 1048576,
        "max_output_tokens": 65536,
        "input_cost_per_token": 0.0000015,    # $1.50/1M input
        "output_cost_per_token": 0.000009,    # $9/1M output
        "litellm_provider": "openrouter",
        "mode": "chat",
        "supports_vision": True,
    },
    "openrouter/google/gemini-3.1-pro-preview": {
        "max_tokens": 1048576,
        "max_input_tokens": 1048576,
        "max_output_tokens": 65536,
        "input_cost_per_token": 0.000002,     # $2/1M input
        "output_cost_per_token": 0.000012,    # $12/1M output
        "litellm_provider": "openrouter",
        "mode": "chat",
        "supports_vision": True,
    },
    "openrouter/google/gemini-2.5-pro": {
        "max_tokens": 1048576,
        "max_input_tokens": 1048576,
        "max_output_tokens": 65536,
        "input_cost_per_token": 0.00000125,   # $1.25/1M input
        "output_cost_per_token": 0.00001,     # $10/1M output
        "litellm_provider": "openrouter",
        "mode": "chat",
        "supports_vision": True,
    },
    "openrouter/google/gemini-2.5-flash": {
        "max_tokens": 1048576,
        "max_input_tokens": 1048576,
        "max_output_tokens": 65535,
        "input_cost_per_token": 0.0000003,    # $0.30/1M input
        "output_cost_per_token": 0.0000025,   # $2.50/1M output
        "litellm_provider": "openrouter",
        "mode": "chat",
        "supports_vision": True,
    },
    # xAI Grok via OpenRouter
    "openrouter/x-ai/grok-4.20": {
        "max_tokens": 2000000,
        "max_input_tokens": 2000000,
        "max_output_tokens": 128000,
        "input_cost_per_token": 0.00000125,   # $1.25/1M input
        "output_cost_per_token": 0.0000025,   # $2.50/1M output
        "litellm_provider": "openrouter",
        "mode": "chat",
    },
    "openrouter/x-ai/grok-4.3": {
        "max_tokens": 1000000,
        "max_input_tokens": 1000000,
        "max_output_tokens": 128000,
        "input_cost_per_token": 0.00000125,   # $1.25/1M input
        "output_cost_per_token": 0.0000025,   # $2.50/1M output
        "litellm_provider": "openrouter",
        "mode": "chat",
    },
    "openrouter/x-ai/grok-build-0.1": {
        "max_tokens": 256000,
        "max_input_tokens": 256000,
        "max_output_tokens": 128000,
        "input_cost_per_token": 0.000001,     # $1/1M input
        "output_cost_per_token": 0.000002,    # $2/1M output
        "litellm_provider": "openrouter",
        "mode": "chat",
    },
    # DeepSeek via OpenRouter
    "openrouter/deepseek/deepseek-v4-pro": {
        "max_tokens": 1048576,
        "max_input_tokens": 1048576,
        "max_output_tokens": 384000,
        "input_cost_per_token": 0.00000043,   # $0.43/1M input
        "output_cost_per_token": 0.00000087,  # $0.87/1M output
        "litellm_provider": "openrouter",
        "mode": "chat",
    },
    "openrouter/deepseek/deepseek-v4-flash": {
        "max_tokens": 1048576,
        "max_input_tokens": 1048576,
        "max_output_tokens": 384000,
        "input_cost_per_token": 0.00000011,   # $0.11/1M input
        "output_cost_per_token": 0.00000022,  # $0.22/1M output
        "litellm_provider": "openrouter",
        "mode": "chat",
    },
    # Meta Llama via OpenRouter
    "openrouter/meta-llama/llama-4-scout": {
        "max_tokens": 10000000,
        "max_input_tokens": 10000000,
        "max_output_tokens": 16384,
        "input_cost_per_token": 0.00000008,   # $0.08/1M input
        "output_cost_per_token": 0.0000003,   # $0.30/1M output
        "litellm_provider": "openrouter",
        "mode": "chat",
    },
    "openrouter/meta-llama/llama-4-maverick": {
        "max_tokens": 1048576,
        "max_input_tokens": 1048576,
        "max_output_tokens": 16384,
        "input_cost_per_token": 0.00000015,   # $0.15/1M input
        "output_cost_per_token": 0.0000006,   # $0.60/1M output
        "litellm_provider": "openrouter",
        "mode": "chat",
    },
}

# Register the custom models with LiteLLM
for model_name, model_info in CUSTOM_MODEL_COSTS.items():
    litellm.register_model({model_name: model_info})

@dataclass
class LLMResponse:
    """Response from LLM."""
    content: str
    model: str
    usage: Optional[Dict[str, int]] = None
    finish_reason: Optional[str] = None


class LLMService:
    """Service for interacting with LLMs through LiteLLM."""
    
    # Supported providers
    SUPPORTED_PROVIDERS = [
        "openai",       # OpenAI direct
        "anthropic",    # Anthropic direct
        "openrouter",   # OpenRouter (100+ models)
        "xai",         # xAI (fast inference)
        "google",       # Google Gemini
        "deepseek",     # DeepSeek
        "ollama",       # Local Ollama
    ]
    
    def __init__(self):
        """Initialize the LLM service."""
        self._setup_api_keys()
    
    def _setup_api_keys(self):
        """Set up API keys from settings."""
        # OpenAI
        if settings.openai_api_key:
            os.environ["OPENAI_API_KEY"] = settings.openai_api_key
        
        # Anthropic
        if settings.anthropic_api_key:
            os.environ["ANTHROPIC_API_KEY"] = settings.anthropic_api_key
        
        # OpenRouter
        if settings.openrouter_api_key:
            os.environ["OPENROUTER_API_KEY"] = settings.openrouter_api_key
        
        # Google (Gemini)
        if settings.google_api_key:
            os.environ["GEMINI_API_KEY"] = settings.google_api_key
            os.environ["GOOGLE_API_KEY"] = settings.google_api_key
        
        # xAI
        if settings.xai_api_key:
            os.environ["XAI_API_KEY"] = settings.xai_api_key
        
        # DeepSeek
        if settings.deepseek_api_key:
            os.environ["DEEPSEEK_API_KEY"] = settings.deepseek_api_key
        
        # Ollama (always available if server is running)
        if settings.ollama_base_url:
            os.environ["OLLAMA_API_BASE"] = settings.ollama_base_url
    
    def _build_messages(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None
    ) -> List[Dict[str, str]]:
        """Build message list for LLM call."""
        messages = []
        
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        if history:
            messages.extend(history)
        
        messages.append({"role": "user", "content": prompt})
        
        return messages
    
    async def complete(
        self,
        prompt: str,
        model: Optional[str] = None,
        system_prompt: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs
    ) -> LLMResponse:
        """
        Generate a completion using the specified model.
        
        Args:
            prompt: The user prompt
            model: Model identifier (e.g., "openai/gpt-5.4", "anthropic/claude-sonnet-4.6")
            system_prompt: Optional system prompt
            history: Optional conversation history
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            
        Returns:
            LLMResponse with the generated content
        """
        model = model or settings.default_model
        messages = self._build_messages(prompt, system_prompt, history)
        
        try:
            response = await acompletion(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            )
            
            content = response.choices[0].message.content
            usage = None
            if hasattr(response, 'usage') and response.usage:
                usage = {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                }
            
            return LLMResponse(
                content=content,
                model=model,
                usage=usage,
                finish_reason=response.choices[0].finish_reason
            )
            
        except Exception as e:
            raise LLMError(f"LLM completion failed: {str(e)}") from e
    
    async def complete_with_tools(
        self,
        prompt: str,
        tools: List[Dict[str, Any]],
        model: Optional[str] = None,
        system_prompt: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Generate a completion with tool calling capability.
        
        Args:
            prompt: The user prompt
            tools: List of tool definitions in OpenAI format
            model: Model identifier
            system_prompt: Optional system prompt
            history: Optional conversation history
            
        Returns:
            Dict with content and optional tool_calls
        """
        model = model or settings.default_model
        messages = self._build_messages(prompt, system_prompt, history)
        
        try:
            response = await acompletion(
                model=model,
                messages=messages,
                tools=tools,
                tool_choice="auto",
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            )
            
            message = response.choices[0].message
            result = {
                "content": message.content,
                "model": model,
                "finish_reason": response.choices[0].finish_reason
            }
            
            if hasattr(message, 'tool_calls') and message.tool_calls:
                result["tool_calls"] = [
                    {
                        "id": tc.id,
                        "name": tc.function.name,
                        "arguments": tc.function.arguments
                    }
                    for tc in message.tool_calls
                ]
            
            return result
            
        except Exception as e:
            raise LLMError(f"LLM tool completion failed: {str(e)}") from e
    
    async def stream(
        self,
        prompt: str,
        model: Optional[str] = None,
        system_prompt: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs
    ) -> AsyncIterator[str]:
        """
        Stream a completion using the specified model.
        
        Yields:
            Chunks of generated text
        """
        model = model or settings.default_model
        messages = self._build_messages(prompt, system_prompt, history)
        
        try:
            response = await acompletion(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
                **kwargs
            )
            
            async for chunk in response:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
                    
        except Exception as e:
            raise LLMError(f"LLM streaming failed: {str(e)}") from e
    
    def complete_sync(
        self,
        prompt: str,
        model: Optional[str] = None,
        system_prompt: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        max_retries: int = 5,
        **kwargs
    ) -> LLMResponse:
        """Synchronous completion for use in threads with retry logic."""
        model = model or settings.default_model
        messages = self._build_messages(prompt, system_prompt, history)
        
        last_exception = None
        for attempt in range(max_retries):
            try:
                response = completion(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    **kwargs
                )
                
                content = response.choices[0].message.content
                usage = None
                if hasattr(response, 'usage') and response.usage:
                    usage = {
                        "prompt_tokens": response.usage.prompt_tokens,
                        "completion_tokens": response.usage.completion_tokens,
                        "total_tokens": response.usage.total_tokens
                    }
                
                return LLMResponse(
                    content=content,
                    model=model,
                    usage=usage,
                    finish_reason=response.choices[0].finish_reason
                )
                
            except (AuthenticationError, RateLimitError, APIConnectionError) as e:
                last_exception = e
                if attempt < max_retries - 1:
                    # Exponential backoff with jitter: 3^attempt seconds (3s, 9s, 27s)
                    wait_time = (3 ** attempt) + (attempt * 0.5)  # Add jitter
                    print(f"[RETRY] LLM API error (attempt {attempt + 1}/{max_retries}): {str(e)[:100]}...")
                    print(f"[RETRY] Waiting {wait_time:.1f}s before retry...")
                    time.sleep(wait_time)
                else:
                    raise LLMError(f"LLM completion failed after {max_retries} attempts: {str(e)}") from e
            except Exception as e:
                # For other exceptions, don't retry
                raise LLMError(f"LLM completion failed: {str(e)}") from e
        
        # Should never reach here, but just in case
        if last_exception:
            raise LLMError(f"LLM completion failed after {max_retries} attempts: {str(last_exception)}") from last_exception
    
    def get_available_models(self) -> List[Dict[str, Any]]:
        """Get list of available models based on configured API keys."""
        return get_available_models()
    
    def get_models_by_provider(self) -> Dict[str, List[Dict[str, Any]]]:
        """Get available models grouped by provider."""
        return get_models_by_provider()
    
    def get_configured_providers(self) -> List[str]:
        """Get list of providers with configured API keys."""
        return settings.get_configured_providers()
    
    @staticmethod
    def list_models() -> List[str]:
        """List IDs of all available models (for backwards compatibility)."""
        models = get_available_models()
        return [m["id"] for m in models]


class LLMError(Exception):
    """Exception raised for LLM errors."""
    pass


# Global service instance
_llm_service: Optional[LLMService] = None


def get_llm_service() -> LLMService:
    """Get or create the LLM service instance."""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service


def reload_llm_service() -> LLMService:
    """Reload LLM service (e.g., after config change)."""
    global _llm_service
    _llm_service = LLMService()
    return _llm_service
