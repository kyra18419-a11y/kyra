"""Config resource for accessing configuration and available models."""

from typing import TYPE_CHECKING, List, Optional

if TYPE_CHECKING:
    from kyra.client.client import KyraClient


class ConfigResource:
    """API resource for accessing configuration."""
    
    def __init__(self, client: "KyraClient"):
        self._client = client
        self._base_path = "/api/v1/config"
    
    def get(self) -> dict:
        """
        Get current server configuration.
        
        Returns:
            Dict with configuration (API keys are masked)
        """
        return self._client.get(f"{self._base_path}/")
    
    def get_models(self, provider: str = None) -> dict:
        """
        Get available models based on configured API keys.
        
        Args:
            provider: Optional filter by provider name
            
        Returns:
            Dict with 'models' list, 'total' count, and 'providers' list
        """
        params = {}
        if provider:
            params["provider"] = provider
        return self._client.get(f"{self._base_path}/models", params=params if params else None)
    
    def get_models_by_provider(self) -> dict:
        """
        Get available models grouped by provider.
        
        Returns:
            Dict with 'providers' dict and 'configured_providers' list
        """
        return self._client.get(f"{self._base_path}/models/by-provider")
    
    def get_all_models(self) -> dict:
        """
        Get all known models (even unconfigured ones).
        
        Returns:
            Dict with 'models' list, 'total' count, and 'configured_providers' list
        """
        return self._client.get(f"{self._base_path}/models/all")
    
    def get_providers(self) -> dict:
        """
        Get all supported providers and their configuration status.
        
        Returns:
            Dict with 'providers' list and 'total' count
        """
        return self._client.get(f"{self._base_path}/providers")
    
    def reload(self) -> dict:
        """
        Reload configuration from environment.
        
        Returns:
            Dict with 'success', 'message', and 'configured_providers'
        """
        return self._client.post(f"{self._base_path}/reload")
    
    def test_model(self, model_id: str) -> dict:
        """
        Test if a model is accessible.
        
        Args:
            model_id: The model identifier to test
            
        Returns:
            Dict with 'success', 'model', 'response' or 'error'
        """
        return self._client.post(f"{self._base_path}/test-model", params={"model_id": model_id})
    
    def get_default_model(self) -> dict:
        """
        Get the current default model.
        
        Returns:
            Dict with 'default_model' and 'available'
        """
        return self._client.get(f"{self._base_path}/default-model")

