"""Agents resource."""

from typing import TYPE_CHECKING, List, Optional

if TYPE_CHECKING:
    from kyra.client.client import KyraClient


class AgentsResource:
    """API resource for managing agents."""
    
    def __init__(self, client: "KyraClient"):
        self._client = client
        self._base_path = "/api/v1/agents"
    
    def list(
        self,
        network_id: str = None,
        skip: int = 0,
        limit: int = 100
    ) -> dict:
        """
        List agents.
        
        Args:
            network_id: Filter by network ID (optional)
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            Dict with 'items' list and 'total' count
        """
        params = {"skip": skip, "limit": limit}
        if network_id:
            params["network_id"] = network_id
        return self._client.get(self._base_path, params=params)
    
    def get(self, agent_id: str) -> dict:
        """
        Get an agent by ID.
        
        Args:
            agent_id: Agent ID
            
        Returns:
            Agent data
        """
        return self._client.get(f"{self._base_path}/{agent_id}")
    
    def create(
        self,
        name: str,
        network_id: str,
        description: str = None,
        role: str = "assistant",
        model: str = "openrouter/x-ai/grok-4.3",
        enabled_tools: List[str] = None,
        specializations: List[str] = None,
        system_prompt: str = None,
    ) -> dict:
        """
        Create a new agent.
        
        Args:
            name: Agent name
            network_id: Network ID the agent belongs to
            description: Optional description
            role: Agent role (assistant, researcher, coder, analyst, writer, custom)
            model: LLM model to use (e.g., "openai/gpt-5.4")
            enabled_tools: List of tool names to enable
            specializations: List of specializations
            system_prompt: Custom system prompt
            
        Returns:
            Created agent data
        """
        data = {
            "name": name,
            "network_id": network_id,
            "role": role,
            "model": model,
        }
        if description:
            data["description"] = description
        if enabled_tools:
            data["enabled_tools"] = enabled_tools
        if specializations:
            data["specializations"] = specializations
        if system_prompt:
            data["system_prompt"] = system_prompt
        
        return self._client.post(self._base_path, json=data)
    
    def update(
        self,
        agent_id: str,
        name: str = None,
        description: str = None,
        role: str = None,
        model: str = None,
        enabled_tools: List[str] = None,
        specializations: List[str] = None,
        system_prompt: str = None,
    ) -> dict:
        """
        Update an agent.
        
        Args:
            agent_id: Agent ID
            name: New name (optional)
            description: New description (optional)
            role: New role (optional)
            model: New model (optional)
            enabled_tools: New enabled tools (optional)
            specializations: New specializations (optional)
            system_prompt: New system prompt (optional)
            
        Returns:
            Updated agent data
        """
        data = {}
        if name is not None:
            data["name"] = name
        if description is not None:
            data["description"] = description
        if role is not None:
            data["role"] = role
        if model is not None:
            data["model"] = model
        if enabled_tools is not None:
            data["enabled_tools"] = enabled_tools
        if specializations is not None:
            data["specializations"] = specializations
        if system_prompt is not None:
            data["system_prompt"] = system_prompt
        
        return self._client.put(f"{self._base_path}/{agent_id}", json=data)
    
    def delete(self, agent_id: str) -> None:
        """
        Delete an agent.
        
        Args:
            agent_id: Agent ID
        """
        self._client.delete(f"{self._base_path}/{agent_id}")
    
    def sleep(self, agent_id: str) -> dict:
        """
        Put an agent to sleep (offline status).
        
        Args:
            agent_id: Agent ID
            
        Returns:
            Updated agent data
        """
        return self._client.post(f"{self._base_path}/{agent_id}/sleep")
    
    def wake(self, agent_id: str) -> dict:
        """
        Wake up an agent (idle status).
        
        Args:
            agent_id: Agent ID
            
        Returns:
            Updated agent data
        """
        return self._client.post(f"{self._base_path}/{agent_id}/wake")

    def deploy(
        self,
        agent_id: str,
        chain: str,
        metadata_uri: str | None = None,
    ) -> dict:
        """
        Deploy an agent to the ERC-8004 IdentityRegistry.

        Args:
            agent_id: Agent ID to deploy
            chain: Network key (e.g., 'eth-sepolia', 'base-sepolia')
            metadata_uri: Optional pre-uploaded metadata URI (skip IPFS upload)

        Returns:
            Deployment result with tx hash, token URI, and on-chain agent id (if available).
        """
        payload = {"chain": chain}
        if metadata_uri:
            payload["metadata_uri"] = metadata_uri
        return self._client.post(f"{self._base_path}/{agent_id}/deploy", json=payload)




