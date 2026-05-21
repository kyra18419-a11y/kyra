"""Configuration API endpoints."""

from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from kyra.server.config import (
    settings, 
    get_settings, 
    reload_settings,
    get_available_models, 
    get_models_by_provider,
    PROVIDER_MODELS
)
from kyra.server.services.llm_service import get_llm_service, reload_llm_service


router = APIRouter()


class X402Config(BaseModel):
    """X402 payment configuration."""
    enabled: bool
    configured: bool
    wallet_address: Optional[str] = None
    facilitator_url: str


class IPFSConfig(BaseModel):
    """IPFS configuration."""
    configured: bool
    api_url: str
    gateway_template: str


class ERC8004Config(BaseModel):
    """ERC-8004 deployment configuration."""
    configured: bool
    wallet_address: Optional[str] = None
    rpc: Dict[str, str]
    ipfs: IPFSConfig


class ConfigResponse(BaseModel):
    """Configuration response model."""
    host: str
    port: int
    debug: bool
    dashboard_port: int
    default_model: str
    max_workers: int
    task_timeout: int
    ollama_base_url: str
    configured_providers: List[str]
    api_keys: Dict[str, bool]
    x402: Optional[X402Config] = None
    erc8004: Optional[ERC8004Config] = None


class ModelInfo(BaseModel):
    """Model information."""
    id: str
    name: str
    provider: str
    context: int
    available: bool = True
    key_provider: str = ""


class ModelsResponse(BaseModel):
    """Models list response."""
    models: List[ModelInfo]
    total: int
    providers: List[str]


class ModelsByProviderResponse(BaseModel):
    """Models grouped by provider."""
    providers: Dict[str, List[ModelInfo]]
    configured_providers: List[str]


class ProviderInfo(BaseModel):
    """Provider information."""
    name: str
    configured: bool
    model_count: int
    env_var: str


class ProvidersResponse(BaseModel):
    """Providers list response."""
    providers: List[ProviderInfo]
    total: int


class UpdateConfigRequest(BaseModel):
    """Request to update configuration."""
    default_model: Optional[str] = None
    ollama_base_url: Optional[str] = None


@router.get("/", response_model=ConfigResponse)
async def get_config():
    """Get current configuration (API keys are masked)."""
    return ConfigResponse(**settings.to_safe_dict())


@router.get("/models", response_model=ModelsResponse)
async def list_available_models(provider: Optional[str] = None):
    """
    List all available models based on configured API keys.
    
    Args:
        provider: Optional filter by provider name
    """
    all_models = get_available_models()
    
    if provider:
        all_models = [m for m in all_models if m.get("key_provider") == provider]
    
    return ModelsResponse(
        models=[ModelInfo(**m) for m in all_models],
        total=len(all_models),
        providers=settings.get_configured_providers()
    )


@router.get("/models/by-provider", response_model=ModelsByProviderResponse)
async def list_models_by_provider():
    """List models grouped by provider."""
    models_by_provider = get_models_by_provider()
    
    # Convert to response format
    providers_dict = {}
    for provider, models in models_by_provider.items():
        providers_dict[provider] = [
            ModelInfo(**m, available=True, key_provider=provider) 
            for m in models
        ]
    
    return ModelsByProviderResponse(
        providers=providers_dict,
        configured_providers=settings.get_configured_providers()
    )


@router.get("/models/all")
async def list_all_models():
    """List all known models (even those without API keys configured)."""
    all_models = []
    configured = settings.get_configured_providers()
    
    for provider, models in PROVIDER_MODELS.items():
        for model in models:
            all_models.append({
                **model,
                "available": provider in configured,
                "key_provider": provider
            })
    
    return {
        "models": all_models,
        "total": len(all_models),
        "configured_providers": configured
    }


@router.get("/providers", response_model=ProvidersResponse)
async def list_providers():
    """List all supported providers and their configuration status."""
    configured = settings.get_configured_providers()
    
    provider_env_vars = {
        "openrouter": "KYRA_OPENROUTER_API_KEY",
        "openai": "KYRA_OPENAI_API_KEY",
        "anthropic": "KYRA_ANTHROPIC_API_KEY",
        "xai": "KYRA_XAI_API_KEY",
        "deepseek": "KYRA_DEEPSEEK_API_KEY",
        "google": "KYRA_GOOGLE_API_KEY",
        "ollama": "KYRA_OLLAMA_BASE_URL (local)",
    }
    
    providers = []
    for provider, models in PROVIDER_MODELS.items():
        providers.append(ProviderInfo(
            name=provider,
            configured=provider in configured,
            model_count=len(models),
            env_var=provider_env_vars.get(provider, f"KYRA_{provider.upper()}_API_KEY")
        ))
    
    return ProvidersResponse(
        providers=providers,
        total=len(providers)
    )


@router.post("/reload")
async def reload_config():
    """
    Reload configuration from environment.
    
    This will re-read environment variables and update the configuration.
    Useful after setting new API keys.
    """
    try:
        new_settings = reload_settings()
        reload_llm_service()
        
        return {
            "success": True,
            "message": "Configuration reloaded",
            "configured_providers": new_settings.get_configured_providers()
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to reload config: {str(e)}"
        )


@router.get("/default-model")
async def get_default_model():
    """Get the current default model."""
    return {
        "default_model": settings.default_model,
        "available": True  # The default model should always be available
    }


@router.post("/test-model")
async def test_model(model_id: str):
    """
    Test if a model is accessible.
    
    Args:
        model_id: The model identifier to test
    """
    import traceback
    llm_service = get_llm_service()
    
    try:
        response = llm_service.complete_sync(
            prompt="Say 'Hello!' and nothing else.",
            model=model_id,
            max_tokens=50,  # Some models require minimum 16 tokens
            temperature=0
        )
        
        return {
            "success": True,
            "model": model_id,
            "response": response.content,
            "usage": response.usage
        }
    except Exception as e:
        # Get full error details
        error_type = type(e).__name__
        error_msg = str(e)
        tb = traceback.format_exc()
        
        # Print to server logs for debugging
        print(f"[TEST-MODEL ERROR] Model: {model_id}")
        print(f"[TEST-MODEL ERROR] Type: {error_type}")
        print(f"[TEST-MODEL ERROR] Message: {error_msg}")
        print(f"[TEST-MODEL ERROR] Traceback:\n{tb}")
        
        return {
            "success": False,
            "model": model_id,
            "error": error_msg,
            "error_type": error_type,
            "traceback": tb
        }

