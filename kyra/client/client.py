"""Main Kyra client."""

from typing import Optional
import httpx

from kyra.client.config import ClientConfig
from kyra.client.exceptions import APIError, ConnectionError
from kyra.client.resources.networks import NetworksResource
from kyra.client.resources.agents import AgentsResource
from kyra.client.resources.tasks import TasksResource
from kyra.client.resources.tools import ToolsResource
from kyra.client.resources.config import ConfigResource
from kyra.client.resources.workspace import WorkspaceResource
from kyra.client.resources.mcp import MCPResource


class KyraClient:
    """
    Kyra Network Python SDK client.
    
    Usage:
        client = KyraClient(base_url="http://localhost:8000")
        
        # Create an network
        network = client.networks.create(name="My Workspace")
        
        # Create an agent
        agent = client.agents.create(
            name="Research Assistant",
            network_id=network["id"],
            model="openai/gpt-5.4"
        )
        
        # Run a task
        task = client.tasks.create(
            network_id=network["id"],
            description="Research AI trends"
        )
        
        # Wait for completion
        result = client.tasks.wait(task["id"])
        print(result["result"]["output"])
    """
    
    def __init__(
        self,
        base_url: str = None,
        api_key: str = None,
        timeout: float = None,
        config: ClientConfig = None,
    ):
        """
        Initialize the Kyra client.
        
        Args:
            base_url: API base URL (default: http://localhost:8000)
            api_key: Optional API key for authentication
            timeout: Request timeout in seconds
            config: ClientConfig instance (overrides other params)
        """
        if config:
            self._config = config
        else:
            self._config = ClientConfig.from_env()
            if base_url:
                self._config.base_url = base_url
            if api_key:
                self._config.api_key = api_key
            if timeout:
                self._config.timeout = timeout
        
        # Initialize HTTP client
        headers = {"Content-Type": "application/json"}
        if self._config.api_key:
            headers["Authorization"] = f"Bearer {self._config.api_key}"
        
        self._http = httpx.Client(
            base_url=self._config.base_url,
            timeout=self._config.timeout,
            headers=headers,
            follow_redirects=True,
        )
        
        # Initialize resources
        self.networks = NetworksResource(self)
        self.agents = AgentsResource(self)
        self.tasks = TasksResource(self)
        self.tools = ToolsResource(self)
        self.config = ConfigResource(self)
        self.workspace = WorkspaceResource(self)
        self.mcp = MCPResource(self)
    
    def _request(
        self,
        method: str,
        path: str,
        json: dict = None,
        params: dict = None,
    ) -> dict:
        """Make an API request."""
        try:
            response = self._http.request(
                method=method,
                url=path,
                json=json,
                params=params,
            )
            
            if response.status_code == 204:
                return {}
            
            if response.status_code >= 400:
                error_data = {}
                try:
                    error_data = response.json()
                except Exception:
                    pass
                
                raise APIError(
                    message=error_data.get("detail", f"API error: {response.status_code}"),
                    status_code=response.status_code,
                    response=error_data,
                )
            
            return response.json()
            
        except httpx.ConnectError as e:
            raise ConnectionError(f"Failed to connect to {self._config.base_url}: {e}")
        except httpx.TimeoutException as e:
            raise ConnectionError(f"Request timeout: {e}")
    
    def get(self, path: str, params: dict = None) -> dict:
        """Make a GET request."""
        return self._request("GET", path, params=params)
    
    def post(self, path: str, json: dict = None, params: dict = None) -> dict:
        """Make a POST request."""
        return self._request("POST", path, json=json, params=params)
    
    def put(self, path: str, json: dict = None, params: dict = None) -> dict:
        """Make a PUT request."""
        return self._request("PUT", path, json=json, params=params)
    
    def delete(self, path: str, params: dict = None) -> dict:
        """Make a DELETE request."""
        return self._request("DELETE", path, params=params)
    
    def health(self) -> dict:
        """Check API health."""
        return self.get("/health")
    
    def close(self):
        """Close the HTTP client."""
        self._http.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, *args):
        self.close()


