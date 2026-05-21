"""ERC-8004 on-chain utilities: network map, ABIs, helpers."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import anyio
import httpx
from eth_account import Account
from eth_account.signers.local import LocalAccount
from web3 import Web3
from web3.middleware.proof_of_authority import ExtraDataToPOAMiddleware
from web3.exceptions import TransactionNotFound

from kyra.server.config import Settings, get_settings
from kyra.server.models.agent import Agent

# Minimal ABI subset needed for registration and event parsing
IDENTITY_REGISTRY_ABI = [
    {
        "inputs": [],
        "name": "register",
        "outputs": [{"internalType": "uint256", "name": "agentId", "type": "uint256"}],
        "stateMutability": "nonpayable",
        "type": "function",
    },
    {
        "inputs": [{"internalType": "string", "name": "tokenUri", "type": "string"}],
        "name": "register",
        "outputs": [{"internalType": "uint256", "name": "agentId", "type": "uint256"}],
        "stateMutability": "nonpayable",
        "type": "function",
    },
    {
        "inputs": [
            {"internalType": "string", "name": "tokenUri", "type": "string"},
            {
                "components": [
                    {"internalType": "string", "name": "key", "type": "string"},
                    {"internalType": "bytes", "name": "value", "type": "bytes"},
                ],
                "internalType": "struct MetadataEntry[]",
                "name": "metadata",
                "type": "tuple[]",
            },
        ],
        "name": "register",
        "outputs": [{"internalType": "uint256", "name": "agentId", "type": "uint256"}],
        "stateMutability": "nonpayable",
        "type": "function",
    },
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True, "internalType": "address", "name": "from", "type": "address"},
            {"indexed": True, "internalType": "address", "name": "to", "type": "address"},
            {"indexed": True, "internalType": "uint256", "name": "tokenId", "type": "uint256"},
        ],
        "name": "Transfer",
        "type": "event",
    },
]


@dataclass(frozen=True)
class ERC8004Network:
    """Network configuration for ERC-8004 registries."""

    name: str
    chain_id: int
    rpc_env: str
    identity_registry: str
    reputation_registry: str
    validation_registry: str


ERC8004_NETWORKS: Dict[str, ERC8004Network] = {
    "eth-sepolia": ERC8004Network(
        name="Ethereum Sepolia",
        chain_id=11155111,
        rpc_env="KYRA_ETH_SEPOLIA_RPC",
        identity_registry="0x8004a6090Cd10A7288092483047B097295Fb8847",
        reputation_registry="0x8004B8FD1A363aa02fDC07635C0c5F94f6Af5B7E",
        validation_registry="0x8004CB39f29c09145F24Ad9dDe2A108C1A2cdfC5",
    ),
    "base-sepolia": ERC8004Network(
        name="Base Sepolia",
        chain_id=84532,
        rpc_env="KYRA_BASE_SEPOLIA_RPC",
        identity_registry="0x8004AA63c570c570eBF15376c0dB199918BFe9Fb",
        reputation_registry="0x8004bd8daB57f14Ed299135749a5CB5c42d341BF",
        validation_registry="0x8004C269D0A5647E51E121FeB226200ECE932d55",
    ),
}


TRANSFER_TOPIC = Web3.keccak(text="Transfer(address,address,uint256)").hex()


class ERC8004ConfigError(RuntimeError):
    """Raised when required network or key configuration is missing."""


def get_network(chain: str) -> ERC8004Network:
    """Resolve network configuration by chain key."""
    if chain not in ERC8004_NETWORKS:
        raise ERC8004ConfigError(f"Unsupported chain '{chain}'. Expected one of: {', '.join(ERC8004_NETWORKS)}")
    return ERC8004_NETWORKS[chain]


def get_rpc_url(network: ERC8004Network, settings: Optional[Settings] = None) -> str:
    """Fetch RPC URL using settings (preferred) or env."""
    if settings:
        field_name = network.rpc_env.replace("KYRA_", "").lower()
        candidate = getattr(settings, field_name, None)
        if candidate:
            return candidate
    rpc_url = os.getenv(network.rpc_env)
    if not rpc_url:
        raise ERC8004ConfigError(f"RPC URL missing for {network.name}. Set {network.rpc_env} in your environment.")
    return rpc_url


def build_web3(rpc_url: str, timeout: int = 10) -> Web3:
    """Create a Web3 instance with POA middleware for testnets."""
    w3 = Web3(Web3.HTTPProvider(rpc_url, request_kwargs={"timeout": timeout}))
    # Sepolia/Base require POA middleware for Clique-style headers
    w3.middleware_onion.inject(ExtraDataToPOAMiddleware, layer=0)
    return w3


def get_signer(private_key: str) -> LocalAccount:
    """Instantiate a signer from a hex private key."""
    if not private_key:
        raise ERC8004ConfigError("ERC-8004 private key is not configured.")
    return Account.from_key(private_key)


def extract_agent_id_from_receipt(receipt: Dict[str, Any]) -> Optional[int]:
    """Parse ERC-721 Transfer logs to recover the minted token/agent ID."""
    for log in receipt.get("logs", []):
        topics = log.get("topics", [])
        if not topics:
            continue
        if topics[0].hex() == TRANSFER_TOPIC:
            # topic order: event sig, from, to, tokenId
            if len(topics) >= 4:
                return int(topics[3].hex(), 16)
    return None


def encode_metadata_entries(metadata: Dict[str, Any]) -> list[dict]:
    """Serialize metadata dict into ABI-compatible MetadataEntry list."""
    entries = []
    for key, value in metadata.items():
        encoded = json.dumps(value).encode() if not isinstance(value, (bytes, bytearray)) else bytes(value)
        entries.append({"key": key, "value": encoded})
    return entries


def build_agent_metadata(agent: Agent) -> Dict[str, Any]:
    """Prepare metadata payload for publishing."""
    return {
        "name": agent.name,
        "description": agent.description or "",
        "role": agent.role.value if hasattr(agent.role, "value") else str(agent.role),
        "model": agent.model,
        "agent_id": agent.id,
        "network_id": agent.network_id,
        "enabled_tools": agent.enabled_tools or [],
        "specializations": agent.specializations or [],
        "status": agent.status.value if hasattr(agent.status, "value") else str(agent.status),
        "created_at": agent.created_at.isoformat() if hasattr(agent, "created_at") else None,
        "updated_at": agent.updated_at.isoformat() if hasattr(agent, "updated_at") else None,
        "metadata_version": "1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


async def upload_metadata_to_ipfs(metadata: Dict[str, Any], settings: Optional[Settings] = None) -> str:
    """Upload metadata JSON to IPFS via Pinata (default) or custom pinning endpoint."""
    settings = settings or get_settings()
    if not settings.ipfs_api_token:
        raise ERC8004ConfigError("IPFS API token missing. Set KYRA_IPFS_API_TOKEN.")

    payload = json.dumps(metadata, separators=(",", ":")).encode()
    headers = {
        "Authorization": f"Bearer {settings.ipfs_api_token}",
    }

    # Pinata expects multipart/form-data with a "file" part
    files = {"file": ("metadata_" + str(metadata["agent_id"]) + ".json", payload, "application/json")}

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(settings.ipfs_api_url, headers=headers, files=files)
        if response.status_code >= 300:
            raise RuntimeError(
                f"Failed to upload metadata to IPFS: {response.status_code} {response.text}"
            )

    try:
        data = response.json()
    except Exception as exc:
        raise RuntimeError(f"Unable to parse IPFS response: {exc}") from exc
    
    print(f"IPFS response: {data}")

    # Pinata returns {"cid": "..."} in uploads API; pinFileToIPFS returns {"IpfsHash": "..."}.
    # Be tolerant to nested structures (e.g., {"data": {"cid": "..."} }).
    cid = (
        data.get("cid")
        or data.get("IpfsHash")
        or data.get("value", {}).get("cid")
        or data.get("cid_v1")
        or data.get("Hash")
        or data.get("data", {}).get("cid")
    )
    if not cid:
        raise RuntimeError(f"IPFS response missing CID. Response keys: {list(data.keys())}")

    return settings.ipfs_gateway_template.format(cid)


def _build_fee_params(w3: Web3, base_params: Dict[str, Any]) -> Dict[str, Any]:
    """Populate dynamic fee fields depending on network capabilities."""
    try:
        fee_history = w3.eth.fee_history(1, "latest", [])
        base_fee = fee_history.get("baseFeePerGas", [None])[-1]
    except Exception:
        fee_history = None
        base_fee = None

    if base_fee:
        try:
            priority_fee = w3.eth.max_priority_fee
        except Exception:
            priority_fee = w3.to_wei(2, "gwei")
        max_fee = int(base_fee + priority_fee * 2)
        return {
            **base_params,
            "maxFeePerGas": max_fee,
            "maxPriorityFeePerGas": priority_fee,
        }

    # Legacy fallback
    gas_price = w3.eth.gas_price
    return {**base_params, "gasPrice": gas_price}


def _send_register_tx(chain: str, metadata_uri: str, settings: Settings) -> Dict[str, Any]:
    """Execute register(tokenUri) on the IdentityRegistry."""
    print(f"[erc8004] _send_register_tx start chain={chain} uri={metadata_uri}")
    network = get_network(chain)
    print(f"[erc8004] using network {network.name} chain_id={network.chain_id} registry={network.identity_registry}")
    rpc_url = get_rpc_url(network, settings)
    print(f"[erc8004] rpc_url resolved length={len(rpc_url) if rpc_url else 0}")
    w3 = build_web3(rpc_url, timeout=10)
    print(f"[erc8004] checking connectivity...")
    try:
        connected = w3.is_connected()
        print(f"[erc8004] web3 connected={connected}")
    except Exception as exc:
        print(f"[erc8004] web3 connectivity check failed: {exc}")
        raise
    signer_key = (
        settings.private_key
        or os.getenv("KYRA_PRIVATE_KEY")
    )
    signer = get_signer(signer_key)
    print(f"[erc8004] signer address={signer.address}")

    registry = w3.eth.contract(
        address=Web3.to_checksum_address(network.identity_registry),
        abi=IDENTITY_REGISTRY_ABI,
    )
    print(f"[erc8004] contract loaded at {network.identity_registry}")

    base_params: Dict[str, Any] = {
        "from": signer.address,
        "nonce": w3.eth.get_transaction_count(signer.address),
        "chainId": network.chain_id,
    }
    print(f"[erc8004] base_params nonce={base_params['nonce']}")
    tx_params = _build_fee_params(w3, base_params)
    print(f"[erc8004] fee params keys={list(tx_params.keys())}")

    tx = registry.functions.register(metadata_uri).build_transaction(tx_params)
    print(f"[erc8004] built tx, estimating gas...")
    gas_estimate = w3.eth.estimate_gas({**tx, "from": signer.address})
    tx["gas"] = int(gas_estimate * 1.2)
    print(f"[erc8004] gas_estimate={gas_estimate} padded={tx['gas']}")

    signed = signer.sign_transaction(tx)
    raw_tx = getattr(signed, "rawTransaction", None) or getattr(signed, "raw_transaction", None)
    if raw_tx is None:
        raise RuntimeError("Signed transaction missing rawTransaction/raw_transaction")
    print(f"[erc8004] tx signed, sending raw tx...")
    tx_hash = w3.eth.send_raw_transaction(raw_tx)
    print(f"[erc8004] tx hash={tx_hash.hex()} waiting for receipt...")
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=180, poll_latency=2)
    print(f"[erc8004] receipt status={receipt.status} block={receipt.blockNumber}")

    agent_id = extract_agent_id_from_receipt(receipt)
    print(f"[erc8004] parsed agent_id={agent_id}")

    return {
        "tx_hash": tx_hash.hex(),
        "agent_id": agent_id,
        "receipt": receipt,
        "network": network.name,
    }


async def deploy_agent_onchain(
    agent: Agent, chain: str, metadata_uri: Optional[str] = None, settings: Optional[Settings] = None
) -> Dict[str, Any]:
    """High-level helper: upload metadata (if needed), register agent, return identifiers."""
    settings = settings or get_settings()

    token_uri = metadata_uri
    if token_uri is None:
        metadata = build_agent_metadata(agent)
        token_uri = await upload_metadata_to_ipfs(metadata, settings=settings)

    tx_result = await anyio.to_thread.run_sync(_send_register_tx, chain, token_uri, settings)

    return {
        "token_uri": token_uri,
        "tx_hash": tx_result["tx_hash"],
        "agent_id": tx_result.get("agent_id"),
        "network": tx_result["network"],
    }


def get_tx_status(chain: str, tx_hash: str, settings: Optional[Settings] = None) -> Dict[str, Any]:
    """Inspect transaction status on chain."""
    settings = settings or get_settings()
    network = get_network(chain)
    rpc_url = get_rpc_url(network, settings)
    w3 = build_web3(rpc_url)

    try:
        receipt = w3.eth.get_transaction_receipt(tx_hash)
        status = "success" if receipt.status == 1 else "failed"
        agent_id = extract_agent_id_from_receipt(receipt)
        return {
            "status": status,
            "block_number": receipt.blockNumber,
            "gas_used": receipt.gasUsed,
            "agent_id": agent_id,
        }
    except TransactionNotFound:
        # Pending or not yet indexed
        try:
            tx = w3.eth.get_transaction(tx_hash)
            return {
                "status": "pending",
                "block_number": tx.blockNumber,
                "nonce": tx.nonce,
            }
        except TransactionNotFound as exc:
            raise ERC8004ConfigError(f"Transaction not found: {tx_hash}") from exc


async def get_tx_status_async(chain: str, tx_hash: str, settings: Optional[Settings] = None) -> Dict[str, Any]:
    """Async wrapper for tx status lookup."""
    return await anyio.to_thread.run_sync(get_tx_status, chain, tx_hash, settings)

