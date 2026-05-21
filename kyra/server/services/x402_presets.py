"""X402 Agent Presets - Curated catalog of known X402-enabled AI agents and services.

X402 Protocol Ecosystem (Dec 2025):

Facilitators (handle payment verification/settlement):
- x402.org      - Base Sepolia, Solana Devnet (testing)
- CDP           - Base, Base Sepolia, Solana, Solana Devnet (production)
- x402.rs       - Base, Base Sepolia, XDC Mainnet (community)
- PayAI         - Solana, Base, Polygon, Avalanche, Sei, Peaq, Iotex + testnets

Resources:
- https://x402.org - Official protocol
- https://x402.gitbook.io - Documentation
- https://x402scan.com - X402 Ecosystem Explorer
- https://github.com/aixbt/x402 - AIXBT integration examples
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum


class NetworkType(str, Enum):
    """Blockchain network types."""
    MAINNET = "mainnet"
    TESTNET = "testnet"


class HttpMethod(str, Enum):
    """HTTP methods for X402 endpoints."""
    GET = "GET"
    POST = "POST"


@dataclass
class ChainSupport:
    """Chain and token support information."""
    chain: str  # e.g., "Base", "Solana", "Polygon"
    network: NetworkType  # mainnet or testnet
    token: str  # e.g., "USDC"
    chain_id: Optional[int] = None  # EVM chain ID if applicable


@dataclass
class InputField:
    """Input field for an agent's input schema."""
    name: str
    type: str  # "string", "number", "boolean", "array", "object"
    description: str
    required: bool = True
    default: Optional[Any] = None
    enum: Optional[List[str]] = None  # For enum types


@dataclass
class X402PresetConfigField:
    """Configuration field required by a preset."""
    name: str
    type: str  # "string", "number", "boolean", "secret"
    description: str
    required: bool = False
    default: Optional[str] = None


@dataclass
class X402Preset:
    """A curated X402 AI agent preset."""
    id: str
    name: str
    description: str
    category: str
    endpoint_url: str
    price: str
    method: HttpMethod = HttpMethod.POST  # HTTP method
    icon: str = "Bot"
    tags: List[str] = field(default_factory=list)
    homepage: Optional[str] = None
    docs_url: Optional[str] = None
    requires_config: bool = False
    config_fields: List[X402PresetConfigField] = field(default_factory=list)
    is_demo: bool = False  # True if this is a demo/test endpoint
    # Chain and payment support
    supported_chains: List[ChainSupport] = field(default_factory=list)
    facilitator: Optional[str] = None  # Which facilitator to use
    # Input schema for agents with specific input requirements
    input_schema: List[InputField] = field(default_factory=list)


# ============== Preset Categories ==============

PRESET_CATEGORIES = {
    "ai-agents": {
        "id": "ai-agents",
        "name": "AI Agents",
        "description": "AI-powered chat agents with X402 payment support",
    },
    "crypto": {
        "id": "crypto",
        "name": "Crypto & Trading",
        "description": "Crypto market data, trading signals, and analytics",
    },
    "tools": {
        "id": "tools",
        "name": "Tools & Utilities",
        "description": "Utility services and developer tools",
    },
}


# ============== Facilitator Information ==============

FACILITATORS = {
    "x402.org": {
        "name": "x402.org (Default)",
        "url": "https://x402.org/facilitator",
        "networks": ["Base Sepolia", "Solana Devnet"],
        "production": False,
        "description": "Default facilitator for testing and development. No setup required.",
    },
    "cdp": {
        "name": "CDP (Coinbase)",
        "url": None,  # Requires CDP API setup
        "networks": ["Base", "Base Sepolia", "Solana", "Solana Devnet"],
        "production": True,
        "description": "Production-ready with KYT/OFAC compliance. Requires CDP API keys.",
        "setup_url": "https://cdp.coinbase.com",
    },
    "x402.rs": {
        "name": "x402.rs (Community)",
        "url": "https://facilitator.x402.rs",
        "networks": ["Base", "Base Sepolia", "XDC Mainnet"],
        "production": True,
        "description": "Community-operated Rust-based facilitator.",
    },
    "payai": {
        "name": "PayAI",
        "url": "https://facilitator.payai.network",
        "networks": ["Solana", "Base", "Polygon", "Avalanche", "Sei", "Peaq", "Iotex"],
        "production": True,
        "description": "Production-ready with wide network support.",
    },
}


# ============== Curated Presets ==============
# Real X402-enabled services from x402scan.com ecosystem

X402_PRESETS: List[X402Preset] = [
    # ===== AIXBT AI Agents (Real, Production) =====
    # From: https://github.com/aixbt/x402
    X402Preset(
        id="aixbt-indigo",
        name="AIXBT Indigo Agent",
        description="Chat with the Indigo AI agent to find what's gaining traction before the rest of the market catches on. Analyzes crypto narratives, trending projects, and emerging opportunities. Automatic refund if no results found.",
        category="ai-agents",
        endpoint_url="https://api.aixbt.tech/x402/v1/agents/indigo",
        price="~$0.01 USDC",
        method=HttpMethod.POST,
        icon="Zap",
        tags=["ai", "crypto", "analysis", "trends", "aixbt"],
        homepage="https://aixbt.tech",
        docs_url="https://docs.aixbt.tech",
        supported_chains=[
            ChainSupport(chain="Base", network=NetworkType.MAINNET, token="USDC", chain_id=8453),
        ],
        facilitator="cdp",
        input_schema=[
            InputField(
                name="messages",
                type="array",
                description="Array of message objects with role and content",
                required=True,
            ),
        ],
    ),
    X402Preset(
        id="aixbt-sapphire",
        name="AIXBT Sapphire Agent",
        description="Chat with the Sapphire AI agent to discover web3 projects. Get insights on emerging protocols, DeFi opportunities, and blockchain innovations. Automatic refund if no results found.",
        category="ai-agents",
        endpoint_url="https://api.aixbt.tech/x402/agents/sapphire",
        price="~$0.01 USDC",
        method=HttpMethod.POST,
        icon="MessageSquare",
        tags=["ai", "crypto", "web3", "defi", "aixbt"],
        homepage="https://aixbt.tech",
        docs_url="https://docs.aixbt.tech",
        supported_chains=[
            ChainSupport(chain="Base", network=NetworkType.MAINNET, token="USDC", chain_id=8453),
        ],
        facilitator="cdp",
        input_schema=[
            InputField(
                name="messages",
                type="array",
                description="Array of message objects with role and content",
                required=True,
            ),
        ],
    ),
    X402Preset(
        id="aixbt-projects",
        name="AIXBT Crypto Projects API",
        description="Get a list of crypto projects with surging momentum along with their signal summaries. Uses GET request with query parameters. Filter by name, ticker, handle, score.",
        category="crypto",
        endpoint_url="https://api.aixbt.tech/x402/v1/projects",
        price="~$0.005 USDC",
        method=HttpMethod.GET,
        icon="BarChart",
        tags=["api", "crypto", "data", "projects", "aixbt"],
        homepage="https://aixbt.tech",
        docs_url="https://docs.aixbt.tech",
        supported_chains=[
            ChainSupport(chain="Base", network=NetworkType.MAINNET, token="USDC", chain_id=8453),
        ],
        facilitator="cdp",
        input_schema=[
            InputField(name="limit", type="number", description="Max results (default: 50, max: 50)", required=False, default=50),
            InputField(name="name", type="string", description="Filter by project name (regex)", required=False),
            InputField(name="ticker", type="string", description="Filter by exact ticker symbol", required=False),
            InputField(name="xHandle", type="string", description="Filter by Twitter/X handle", required=False),
            InputField(name="sortBy", type="string", description="Sort by field", required=False, default="score", enum=["score", "popularityScore"]),
            InputField(name="minScore", type="number", description="Minimum score filter", required=False),
        ],
    ),
    
    # ===== Top Agents from x402scan.com =====
    # Source: https://www.x402scan.com/resources
    
    X402Preset(
        id="dexter",
        name="Dexter",
        description="Crypto agent that talks back. Realtime voice, multi-agent chat, and MCP tooling in a single adaptive crypto workspace. 288K+ requests processed.",
        category="ai-agents",
        endpoint_url="https://api.dexter.cash",
        price="Varies",
        method=HttpMethod.POST,
        icon="MessageSquare",
        tags=["ai", "crypto", "voice", "mcp", "chat"],
        homepage="https://dexter.cash",
        supported_chains=[
            ChainSupport(chain="Base", network=NetworkType.MAINNET, token="USDC", chain_id=8453),
        ],
    ),
    X402Preset(
        id="ainx402",
        name="AinX402 Knowledge Hub",
        description="Creating the world's knowledge hub. AI-powered knowledge and research platform. 328K+ requests processed.",
        category="ai-agents",
        endpoint_url="https://ainalyst-api.xyz",
        price="Varies",
        method=HttpMethod.POST,
        icon="BookOpen",
        tags=["ai", "knowledge", "research", "search"],
        homepage="https://ainalyst-api.xyz",
        supported_chains=[
            ChainSupport(chain="Base", network=NetworkType.MAINNET, token="USDC", chain_id=8453),
        ],
    ),
    X402Preset(
        id="x402-secure",
        name="x402-secure (t54.ai)",
        description="The trust layer for x402 ecosystem. Security verification and trust services powered by t54.ai. 562K+ requests processed.",
        category="tools",
        endpoint_url="https://x402-secure-api.t54.ai",
        price="Varies",
        method=HttpMethod.POST,
        icon="Shield",
        tags=["security", "trust", "verification"],
        homepage="https://t54.ai",
        supported_chains=[
            ChainSupport(chain="Base", network=NetworkType.MAINNET, token="USDC", chain_id=8453),
        ],
    ),
    X402Preset(
        id="ai-ape-signals",
        name="AI Ape Signals",
        description="Premium crypto trading signals powered by AI. Pay per call with x402 gasless payments on Base chain. 122K+ requests processed.",
        category="crypto",
        endpoint_url="https://x402.aiape.tech",
        price="Varies",
        method=HttpMethod.POST,
        icon="TrendingUp",
        tags=["trading", "signals", "ai", "crypto"],
        homepage="https://aiape.tech",
        supported_chains=[
            ChainSupport(chain="Base", network=NetworkType.MAINNET, token="USDC", chain_id=8453),
        ],
    ),
    X402Preset(
        id="dex402",
        name="DEX402",
        description="The 1st Trading Terminal on Solana with 0% Fees. Pioneering x402 technology. Intelligence by D3G3N AI Agent. 105K+ requests.",
        category="crypto",
        endpoint_url="https://x402-api.dexfun.ai",
        price="Varies",
        method=HttpMethod.POST,
        icon="LineChart",
        tags=["trading", "solana", "dex", "ai"],
        homepage="https://dexfun.ai",
        supported_chains=[
            ChainSupport(chain="Solana", network=NetworkType.MAINNET, token="USDC"),
        ],
        facilitator="payai",
    ),
    X402Preset(
        id="lucy",
        name="Lucy OS",
        description="Agentic Operating System for Crypto. Your AI-powered crypto assistant. 62K+ requests processed.",
        category="ai-agents",
        endpoint_url="https://x402.lucyos.ai",
        price="Varies",
        method=HttpMethod.POST,
        icon="Cpu",
        tags=["ai", "crypto", "assistant", "os"],
        homepage="https://lucyos.ai",
        supported_chains=[
            ChainSupport(chain="Base", network=NetworkType.MAINNET, token="USDC", chain_id=8453),
        ],
    ),
    X402Preset(
        id="questflow",
        name="Questflow",
        description="The orchestration layer for the multi-agent economy. Orchestrates AI agents to take actions and earn rewards autonomously on-chain. 120K+ transactions.",
        category="ai-agents",
        endpoint_url="https://api.questflow.ai",
        price="Varies",
        method=HttpMethod.POST,
        icon="Workflow",
        tags=["ai", "agents", "orchestration", "automation"],
        homepage="https://questflow.ai",
        supported_chains=[
            ChainSupport(chain="Base", network=NetworkType.MAINNET, token="USDC", chain_id=8453),
        ],
    ),
    X402Preset(
        id="aimo-network",
        name="AiMo Network",
        description="Decentralized AI Marketplace via Permissionless Unified API. Access AI models with micropayments. 136K+ requests.",
        category="ai-agents",
        endpoint_url="https://devnet.aimo.network",
        price="Varies",
        method=HttpMethod.POST,
        icon="Network",
        tags=["ai", "marketplace", "decentralized", "api"],
        homepage="https://aimo.network",
        supported_chains=[
            ChainSupport(chain="Base", network=NetworkType.MAINNET, token="USDC", chain_id=8453),
        ],
    ),
    X402Preset(
        id="lisa",
        name="LISA Security Analyzer",
        description="LLM-powered Intelligent Security Analyzer for Solidity Smart Contracts. Audit your contracts with AI.",
        category="tools",
        endpoint_url="https://agentlisa.ai",
        price="Varies",
        method=HttpMethod.POST,
        icon="Shield",
        tags=["security", "solidity", "audit", "smart-contracts"],
        homepage="https://agentlisa.ai",
        supported_chains=[
            ChainSupport(chain="Base", network=NetworkType.MAINNET, token="USDC", chain_id=8453),
        ],
    ),
    X402Preset(
        id="gloria-terminal",
        name="Gloria Terminal",
        description="AI-powered news intelligence platform. Real-time sentiment analysis and market intelligence for crypto.",
        category="crypto",
        endpoint_url="https://api.itsgloria.ai",
        price="Varies",
        method=HttpMethod.POST,
        icon="Newspaper",
        tags=["news", "sentiment", "ai", "intelligence"],
        homepage="https://itsgloria.ai",
        supported_chains=[
            ChainSupport(chain="Base", network=NetworkType.MAINNET, token="USDC", chain_id=8453),
        ],
    ),
    X402Preset(
        id="heurist-mesh",
        name="Heurist Mesh",
        description="The Web3 skills library for agents. Equip your AI with crypto market alpha. Create dedicated MCP servers with 100+ Web3 tools.",
        category="tools",
        endpoint_url="https://mesh.heurist.xyz",
        price="Varies",
        method=HttpMethod.POST,
        icon="Layers",
        tags=["web3", "tools", "mcp", "skills"],
        homepage="https://heurist.xyz",
        supported_chains=[
            ChainSupport(chain="Base", network=NetworkType.MAINNET, token="USDC", chain_id=8453),
        ],
    ),
    X402Preset(
        id="token-metrics",
        name="Token Metrics API",
        description="Best Crypto Trading API for Bots, Dashboards & AI Agents. Build trading bots and analytics dashboards.",
        category="crypto",
        endpoint_url="https://api.tokenmetrics.com",
        price="Varies",
        method=HttpMethod.POST,
        icon="BarChart",
        tags=["trading", "api", "analytics", "bots"],
        homepage="https://tokenmetrics.com",
        supported_chains=[
            ChainSupport(chain="Base", network=NetworkType.MAINNET, token="USDC", chain_id=8453),
        ],
    ),
    X402Preset(
        id="mode-trading-data",
        name="Mode x402 Trading Data",
        description="Complete library of signals and indicators for intelligent trading agents on Mode network.",
        category="crypto",
        endpoint_url="https://x402.mode.network",
        price="Varies",
        method=HttpMethod.GET,
        icon="TrendingUp",
        tags=["trading", "signals", "indicators", "mode"],
        homepage="https://mode.network",
        supported_chains=[
            ChainSupport(chain="Base", network=NetworkType.MAINNET, token="USDC", chain_id=8453),
        ],
    ),
    X402Preset(
        id="minifetch",
        name="Minifetch",
        description="Fetch metadata from any webpage with pay-as-you-go micropayments. No account setup, no monthly fees.",
        category="tools",
        endpoint_url="https://minifetch.com",
        price="~$0.001",
        method=HttpMethod.GET,
        icon="Globe",
        tags=["metadata", "web", "scraping", "utility"],
        homepage="https://minifetch.com",
        supported_chains=[
            ChainSupport(chain="Base", network=NetworkType.MAINNET, token="USDC", chain_id=8453),
        ],
        input_schema=[
            InputField(name="url", type="string", description="URL to fetch metadata from", required=True),
        ],
    ),
    X402Preset(
        id="polymarketeer",
        name="Polymarketeer",
        description="AI-powered chat application with prediction market insights and Echo billing integration.",
        category="ai-agents",
        endpoint_url="https://polymarketeer.vercel.app",
        price="Varies",
        method=HttpMethod.POST,
        icon="MessageSquare",
        tags=["predictions", "polymarket", "ai", "chat"],
        homepage="https://polymarketeer.vercel.app",
        supported_chains=[
            ChainSupport(chain="Base", network=NetworkType.MAINNET, token="USDC", chain_id=8453),
        ],
    ),
]


class X402PresetService:
    """Service for managing X402 presets."""
    
    def __init__(self):
        """Initialize the preset service."""
        self._presets = {p.id: p for p in X402_PRESETS}
        self._categories = PRESET_CATEGORIES
        self._facilitators = FACILITATORS
    
    def list_presets(
        self,
        category: Optional[str] = None,
        search: Optional[str] = None,
        include_demos: bool = True,
        chain: Optional[str] = None,
        mainnet_only: bool = False,
        method: Optional[HttpMethod] = None
    ) -> List[X402Preset]:
        """
        List all presets, optionally filtered by category, search term, chain, method, or network type.
        """
        presets = list(self._presets.values())
        
        # Filter out demos if requested
        if not include_demos:
            presets = [p for p in presets if not p.is_demo]
        
        # Filter by category
        if category:
            presets = [p for p in presets if p.category == category]
        
        # Filter by HTTP method
        if method:
            presets = [p for p in presets if p.method == method]
        
        # Filter by chain
        if chain:
            chain_lower = chain.lower()
            presets = [
                p for p in presets 
                if any(c.chain.lower() == chain_lower for c in p.supported_chains)
            ]
        
        # Filter mainnet only
        if mainnet_only:
            presets = [
                p for p in presets
                if any(c.network == NetworkType.MAINNET for c in p.supported_chains)
            ]
        
        # Filter by search term
        if search:
            search_lower = search.lower()
            presets = [
                p for p in presets
                if search_lower in p.name.lower()
                or search_lower in p.description.lower()
                or any(search_lower in tag.lower() for tag in p.tags)
            ]
        
        return presets
    
    def get_preset(self, preset_id: str) -> Optional[X402Preset]:
        """Get a preset by ID."""
        return self._presets.get(preset_id)
    
    def list_categories(self) -> List[Dict]:
        """List all preset categories with counts."""
        categories = []
        for cat_id, cat_info in self._categories.items():
            count = len([p for p in self._presets.values() if p.category == cat_id])
            categories.append({
                "id": cat_id,
                "name": cat_info["name"],
                "description": cat_info["description"],
                "count": count
            })
        return categories
    
    def list_facilitators(self) -> Dict:
        """List all known facilitators and their supported networks."""
        return self._facilitators
    
    def search_presets(self, query: str) -> List[X402Preset]:
        """Search presets by query."""
        return self.list_presets(search=query)
    
    def get_production_presets(self) -> List[X402Preset]:
        """Get only production-ready (non-demo, mainnet) endpoints."""
        return self.list_presets(include_demos=False, mainnet_only=True)
    
    def get_presets_by_chain(self, chain: str) -> List[X402Preset]:
        """Get presets that support a specific chain."""
        return self.list_presets(chain=chain)
    
    def get_presets_by_method(self, method: HttpMethod) -> List[X402Preset]:
        """Get presets that use a specific HTTP method."""
        return self.list_presets(method=method)


# Global service instance
_preset_service: Optional[X402PresetService] = None


def get_x402_preset_service() -> X402PresetService:
    """Get or create the X402 preset service instance."""
    global _preset_service
    if _preset_service is None:
        _preset_service = X402PresetService()
    return _preset_service
