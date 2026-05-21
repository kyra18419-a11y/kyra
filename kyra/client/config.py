"""Client configuration."""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
import json


@dataclass
class ClientConfig:
    """Configuration for the Kyra client."""
    
    base_url: str = "http://localhost:8000"
    timeout: float = 30.0
    
    # Optional API key (for hosted service)
    api_key: Optional[str] = None
    
    @classmethod
    def from_env(cls) -> "ClientConfig":
        """Create config from environment variables."""
        return cls(
            base_url=os.environ.get("KYRA_BASE_URL", "http://localhost:8000"),
            timeout=float(os.environ.get("KYRA_TIMEOUT", "30.0")),
            api_key=os.environ.get("KYRA_API_KEY"),
        )
    
    @classmethod
    def from_file(cls, path: Optional[str] = None) -> "ClientConfig":
        """Load config from file."""
        if path is None:
            path = Path.home() / ".kyra" / "config.json"
        else:
            path = Path(path)
        
        if path.exists():
            with open(path) as f:
                data = json.load(f)
                return cls(**data)
        
        return cls()
    
    def save(self, path: Optional[str] = None):
        """Save config to file."""
        if path is None:
            config_dir = Path.home() / ".kyra"
            config_dir.mkdir(parents=True, exist_ok=True)
            path = config_dir / "config.json"
        else:
            path = Path(path)
        
        with open(path, "w") as f:
            json.dump({
                "base_url": self.base_url,
                "timeout": self.timeout,
                "api_key": self.api_key,
            }, f, indent=2)




