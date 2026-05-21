"""Server configuration."""

import os
from pathlib import Path
from functools import lru_cache
from typing import Optional, List, Dict, Any

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings."""
    
    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    
    # Database
    database_url: str = "sqlite:///./kyra.db"
    
    # Dashboard
    dashboard_port: int = 3000
    auto_open_browser: bool = True
    
    # LLM API Keys - All supported providers
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    openrouter_api_key: Optional[str] = None
    google_api_key: Optional[str] = None  # For Gemini
    xai_api_key: Optional[str] = None
    deepseek_api_key: Optional[str] = None
    
    # Local LLM settings
    ollama_base_url: str = "http://localhost:11434"
    
    # Default model (use provider prefix)
    default_model: str = "openrouter/openai/gpt-5.4"
    
    # Task execution
    max_workers: int = 4
    task_timeout: int = 300  # seconds
    
    private_key: Optional[str] = None
    
    # X402 Payment Protocol settings
    x402_enabled: bool = True
    x402_facilitator_url: str = "https://x402.org/facilitator"

    # ERC-8004 deployment
    eth_sepolia_rpc: Optional[str] = "https://ethereum-sepolia-rpc.publicnode.com"
    base_sepolia_rpc: Optional[str] = "https://sepolia-preconf.base.org"
    ipfs_api_url: str = "https://uploads.pinata.cloud/v3/files"
    ipfs_api_token: Optional[str] = None
    ipfs_gateway_template: str = "https://gateway.pinata.cloud/ipfs/{}"
    
    class Config:
        env_prefix = "KYRA_"
        env_file = ".env"
        extra = "ignore"
    
    def get_configured_providers(self) -> List[str]:
        """Get list of providers with configured API keys."""
        providers = []
        
        if self.openrouter_api_key:
            providers.append("openrouter")
        if self.openai_api_key:
            providers.append("openai")
        if self.anthropic_api_key:
            providers.append("anthropic")
        if self.google_api_key:
            providers.append("google")  # Gemini
        if self.xai_api_key:
            providers.append("xai")
        if self.deepseek_api_key:
            providers.append("deepseek")
        
        # Ollama is always available (local)
        providers.append("ollama")
        
        return providers
    
    def get_x402_wallet_address(self) -> Optional[str]:
        """Get wallet address from private key (if configured)."""
        if not self.private_key:
            return None
        try:
            from eth_account import Account
            account = Account.from_key(self.private_key)
            return account.address
        except Exception:
            return None
    
    def is_x402_configured(self) -> bool:
        """Check if X402 payments are properly configured."""
        return bool(self.x402_enabled and self.private_key)
    
    def to_safe_dict(self) -> Dict[str, Any]:
        """Return settings as dict with API keys masked."""
        return {
            "host": self.host,
            "port": self.port,
            "debug": self.debug,
            "dashboard_port": self.dashboard_port,
            "default_model": self.default_model,
            "max_workers": self.max_workers,
            "task_timeout": self.task_timeout,
            "ollama_base_url": self.ollama_base_url,
            "configured_providers": self.get_configured_providers(),
            "api_keys": {
                "openrouter": bool(self.openrouter_api_key),
                "openai": bool(self.openai_api_key),
                "anthropic": bool(self.anthropic_api_key),
                "google": bool(self.google_api_key),
                "xai": bool(self.xai_api_key),
                "deepseek": bool(self.deepseek_api_key),
                "ollama": True,
            },
            "x402": {
                "enabled": self.x402_enabled,
                "configured": self.is_x402_configured(),
                "wallet_address": self.get_x402_wallet_address(),
                "facilitator_url": self.x402_facilitator_url,
            },
            "erc8004": {
                "configured": bool(self.private_key),
                "wallet_address": self.get_x402_wallet_address() if self.private_key else None,
                "rpc": {
                    "eth_sepolia": self.eth_sepolia_rpc,
                    "base_sepolia": self.base_sepolia_rpc,
                },
                "ipfs": {
                    "configured": bool(self.ipfs_api_token),
                    "api_url": self.ipfs_api_url,
                    "gateway_template": self.ipfs_gateway_template,
                },
            },
        }


# Provider-specific model catalogs
PROVIDER_MODELS: Dict[str, List[Dict[str, Any]]] = {
    "openrouter": [
        # OpenAI via OpenRouter
        {"id": "openrouter/openai/gpt-5.5-pro", "name": "GPT-5.5 Pro", "provider": "OpenAI", "context": 1050000},
        {"id": "openrouter/openai/gpt-5.5", "name": "GPT-5.5", "provider": "OpenAI", "context": 1050000},
        {"id": "openrouter/openai/gpt-5.4-pro", "name": "GPT-5.4 Pro", "provider": "OpenAI", "context": 1050000},
        {"id": "openrouter/openai/gpt-5.4", "name": "GPT-5.4", "provider": "OpenAI", "context": 1050000},
        {"id": "openrouter/openai/gpt-5.4-mini", "name": "GPT-5.4 Mini", "provider": "OpenAI", "context": 400000},
        {"id": "openrouter/openai/gpt-5.4-nano", "name": "GPT-5.4 Nano", "provider": "OpenAI", "context": 400000},
        {"id": "openrouter/openai/gpt-5.3-codex", "name": "GPT-5.3 Codex", "provider": "OpenAI", "context": 400000},
        {"id": "openrouter/openai/gpt-4.1", "name": "GPT-4.1", "provider": "OpenAI", "context": 1047576},
        {"id": "openrouter/openai/gpt-4.1-mini", "name": "GPT-4.1 Mini", "provider": "OpenAI", "context": 1047576},
        # Anthropic via OpenRouter
        {"id": "openrouter/anthropic/claude-opus-4.7", "name": "Claude Opus 4.7", "provider": "Anthropic", "context": 1000000},
        {"id": "openrouter/anthropic/claude-opus-4.6", "name": "Claude Opus 4.6", "provider": "Anthropic", "context": 1000000},
        {"id": "openrouter/anthropic/claude-sonnet-4.6", "name": "Claude Sonnet 4.6", "provider": "Anthropic", "context": 1000000},
        {"id": "openrouter/anthropic/claude-sonnet-4.5", "name": "Claude Sonnet 4.5", "provider": "Anthropic", "context": 1000000},
        {"id": "openrouter/anthropic/claude-haiku-4.5", "name": "Claude Haiku 4.5", "provider": "Anthropic", "context": 200000},
        # Google via OpenRouter
        {"id": "openrouter/google/gemini-3.5-flash", "name": "Gemini 3.5 Flash", "provider": "Google", "context": 1048576},
        {"id": "openrouter/google/gemini-3.1-pro-preview", "name": "Gemini 3.1 Pro Preview", "provider": "Google", "context": 1048576},
        {"id": "openrouter/google/gemini-2.5-pro", "name": "Gemini 2.5 Pro", "provider": "Google", "context": 1048576},
        {"id": "openrouter/google/gemini-2.5-flash", "name": "Gemini 2.5 Flash", "provider": "Google", "context": 1048576},
        # xAI via OpenRouter
        {"id": "openrouter/x-ai/grok-4.20", "name": "Grok 4.20", "provider": "xAI", "context": 2000000},
        {"id": "openrouter/x-ai/grok-4.3", "name": "Grok 4.3", "provider": "xAI", "context": 1000000},
        {"id": "openrouter/x-ai/grok-build-0.1", "name": "Grok Build 0.1", "provider": "xAI", "context": 256000},
        # DeepSeek via OpenRouter
        {"id": "openrouter/deepseek/deepseek-v4-pro", "name": "DeepSeek V4 Pro", "provider": "DeepSeek", "context": 1048576},
        {"id": "openrouter/deepseek/deepseek-v4-flash", "name": "DeepSeek V4 Flash", "provider": "DeepSeek", "context": 1048576},
        {"id": "openrouter/deepseek/deepseek-r1", "name": "DeepSeek R1", "provider": "DeepSeek", "context": 163840},
        # Meta via OpenRouter
        {"id": "openrouter/meta-llama/llama-4-scout", "name": "Llama 4 Scout", "provider": "Meta", "context": 10000000},
        {"id": "openrouter/meta-llama/llama-4-maverick", "name": "Llama 4 Maverick", "provider": "Meta", "context": 1048576},
    ],
    "openai": [
        {"id": "gpt-5.5-pro", "name": "GPT-5.5 Pro", "provider": "OpenAI", "context": 1050000},
        {"id": "gpt-5.5", "name": "GPT-5.5", "provider": "OpenAI", "context": 1050000},
        {"id": "gpt-5.4-pro", "name": "GPT-5.4 Pro", "provider": "OpenAI", "context": 1050000},
        {"id": "gpt-5.4", "name": "GPT-5.4", "provider": "OpenAI", "context": 1050000},
        {"id": "gpt-5.4-mini", "name": "GPT-5.4 Mini", "provider": "OpenAI", "context": 400000},
        {"id": "gpt-5.4-nano", "name": "GPT-5.4 Nano", "provider": "OpenAI", "context": 400000},
        {"id": "gpt-5.3-codex", "name": "GPT-5.3 Codex", "provider": "OpenAI", "context": 400000},
        {"id": "gpt-4.1", "name": "GPT-4.1", "provider": "OpenAI", "context": 1047576},
        {"id": "gpt-4.1-mini", "name": "GPT-4.1 Mini", "provider": "OpenAI", "context": 1047576},
    ],
    "anthropic": [
        {"id": "claude-opus-4.7", "name": "Claude Opus 4.7", "provider": "Anthropic", "context": 1000000},
        {"id": "claude-opus-4.6", "name": "Claude Opus 4.6", "provider": "Anthropic", "context": 1000000},
        {"id": "claude-sonnet-4.6", "name": "Claude Sonnet 4.6", "provider": "Anthropic", "context": 1000000},
        {"id": "claude-sonnet-4.5", "name": "Claude Sonnet 4.5", "provider": "Anthropic", "context": 1000000},
        {"id": "claude-haiku-4.5", "name": "Claude Haiku 4.5", "provider": "Anthropic", "context": 200000},
    ],
    "google": [
        {"id": "gemini/gemini-3.5-flash", "name": "Gemini 3.5 Flash", "provider": "Google", "context": 1048576},
        {"id": "gemini/gemini-3.1-pro-preview", "name": "Gemini 3.1 Pro Preview", "provider": "Google", "context": 1048576},
        {"id": "gemini/gemini-2.5-pro", "name": "Gemini 2.5 Pro", "provider": "Google", "context": 1048576},
        {"id": "gemini/gemini-2.5-flash", "name": "Gemini 2.5 Flash", "provider": "Google", "context": 1048576},
    ],
    "xai": [
        {"id": "xai/grok-4.20", "name": "Grok 4.20", "provider": "xAI", "context": 2000000},
        {"id": "xai/grok-4.3", "name": "Grok 4.3", "provider": "xAI", "context": 1000000},
        {"id": "xai/grok-build-0.1", "name": "Grok Build 0.1", "provider": "xAI", "context": 256000},
    ],
    "deepseek": [
        {"id": "deepseek/deepseek-v4-pro", "name": "DeepSeek V4 Pro", "provider": "DeepSeek", "context": 1048576},
        {"id": "deepseek/deepseek-v4-flash", "name": "DeepSeek V4 Flash", "provider": "DeepSeek", "context": 1048576},
        {"id": "deepseek/deepseek-r1", "name": "DeepSeek R1", "provider": "DeepSeek", "context": 163840},
    ],
    "ollama": [
        {"id": "ollama/llama-4-scout", "name": "Llama 4 Scout", "provider": "Ollama (Local)", "context": 10000000},
        {"id": "ollama/llama-4-maverick", "name": "Llama 4 Maverick", "provider": "Ollama (Local)", "context": 1048576},
    ],
}


def get_available_models(settings_instance: Settings = None) -> List[Dict[str, Any]]:
    """Get list of available models based on configured API keys."""
    if settings_instance is None:
        settings_instance = get_settings()
    
    available_models = []
    configured_providers = settings_instance.get_configured_providers()
    
    for provider in configured_providers:
        if provider in PROVIDER_MODELS:
            for model in PROVIDER_MODELS[provider]:
                available_models.append({
                    **model,
                    "available": True,
                    "key_provider": provider
                })
    
    return available_models


def get_models_by_provider(settings_instance: Settings = None) -> Dict[str, List[Dict[str, Any]]]:
    """Get available models grouped by provider."""
    if settings_instance is None:
        settings_instance = get_settings()
    
    result = {}
    configured_providers = settings_instance.get_configured_providers()
    
    for provider in configured_providers:
        if provider in PROVIDER_MODELS:
            result[provider] = PROVIDER_MODELS[provider]
    
    return result


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


def reload_settings() -> Settings:
    """Reload settings (clears cache)."""
    get_settings.cache_clear()
    return get_settings()


# Convenience access
settings = get_settings()
