"""X402 Payment Service for interacting with X402-enabled AI agents."""

import json
from datetime import datetime
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field

import httpx
from eth_account import Account

from kyra.server.config import settings


# USDC Contract Addresses
USDC_CONTRACTS = {
    "base": {
        "address": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
        "chain_id": 8453,
        "rpc": "https://mainnet.base.org",
        "name": "Base Mainnet",
    },
    "base_sepolia": {
        "address": "0x036CbD53842c5426634e7929541eC2318f3dCF7e",
        "chain_id": 84532,
        "rpc": "https://sepolia.base.org",
        "name": "Base Sepolia",
    },
}


@dataclass
class WalletBalance:
    """Balance for a specific chain."""
    chain: str
    chain_name: str
    balance: str  # Human readable with decimals
    balance_raw: str  # Raw wei/smallest unit
    token: str
    chain_id: int
    error: Optional[str] = None


@dataclass
class WalletInfo:
    """Wallet information."""
    configured: bool
    enabled: bool
    address: Optional[str]
    facilitator_url: str
    balances: List[WalletBalance] = field(default_factory=list)


@dataclass
class X402PaymentResult:
    """Result of an X402 payment request."""
    success: bool
    response: Optional[str] = None
    error: Optional[str] = None
    payment_made: bool = False
    amount_paid: Optional[str] = None
    transaction_hash: Optional[str] = None


@dataclass
class X402DiscoveryResult:
    """Result of X402 endpoint discovery."""
    success: bool
    is_x402: bool = False
    pay_to_address: Optional[str] = None
    price: Optional[str] = None
    accepts: Optional[List[Dict[str, Any]]] = None
    error: Optional[str] = None


class X402Service:
    """Service for X402 payment protocol interactions."""
    
    def __init__(self):
        """Initialize the X402 service."""
        self._account: Optional[Account] = None
        self._setup_wallet()
    
    def _setup_wallet(self):
        """Set up the Ethereum wallet from private key."""
        if settings.private_key:
            try:
                self._account = Account.from_key(settings.private_key)
            except Exception as e:
                print(f"[X402] Failed to initialize wallet: {e}")
                self._account = None
    
    def get_wallet_info(self) -> WalletInfo:
        """Get wallet configuration status."""
        return WalletInfo(
            configured=self._account is not None,
            enabled=settings.x402_enabled,
            address=self._account.address if self._account else None,
            facilitator_url=settings.x402_facilitator_url,
            balances=[]
        )
    
    async def get_wallet_info_with_balances(self) -> WalletInfo:
        """Get wallet info including USDC balances on supported chains."""
        info = self.get_wallet_info()
        
        if not info.configured or not info.address:
            return info
        
        # Fetch balances for all supported chains
        balances = []
        for chain_key, chain_info in USDC_CONTRACTS.items():
            balance = await self._fetch_usdc_balance(
                address=info.address,
                usdc_contract=chain_info["address"],
                rpc_url=chain_info["rpc"],
                chain_name=chain_info["name"],
                chain_id=chain_info["chain_id"],
                chain_key=chain_key
            )
            balances.append(balance)
        
        info.balances = balances
        return info
    
    async def _fetch_usdc_balance(
        self,
        address: str,
        usdc_contract: str,
        rpc_url: str,
        chain_name: str,
        chain_id: int,
        chain_key: str
    ) -> WalletBalance:
        """Fetch USDC balance for a wallet on a specific chain."""
        try:
            # ERC20 balanceOf function signature
            # balanceOf(address) = 0x70a08231
            # Pad address to 32 bytes
            padded_address = address[2:].lower().zfill(64)
            data = f"0x70a08231{padded_address}"
            
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    rpc_url,
                    json={
                        "jsonrpc": "2.0",
                        "method": "eth_call",
                        "params": [
                            {
                                "to": usdc_contract,
                                "data": data
                            },
                            "latest"
                        ],
                        "id": 1
                    },
                    headers={"Content-Type": "application/json"}
                )
                
                if response.status_code == 200:
                    result = response.json()
                    if "result" in result:
                        # USDC has 6 decimals
                        balance_raw = int(result["result"], 16)
                        balance_human = balance_raw / 1_000_000
                        
                        return WalletBalance(
                            chain=chain_key,
                            chain_name=chain_name,
                            balance=f"{balance_human:.6f}",
                            balance_raw=str(balance_raw),
                            token="USDC",
                            chain_id=chain_id
                        )
                    elif "error" in result:
                        return WalletBalance(
                            chain=chain_key,
                            chain_name=chain_name,
                            balance="0",
                            balance_raw="0",
                            token="USDC",
                            chain_id=chain_id,
                            error=result["error"].get("message", "RPC error")
                        )
                
                return WalletBalance(
                    chain=chain_key,
                    chain_name=chain_name,
                    balance="0",
                    balance_raw="0",
                    token="USDC",
                    chain_id=chain_id,
                    error=f"HTTP {response.status_code}"
                )
                
        except Exception as e:
            return WalletBalance(
                chain=chain_key,
                chain_name=chain_name,
                balance="0",
                balance_raw="0",
                token="USDC",
                chain_id=chain_id,
                error=str(e)
            )
    
    def is_configured(self) -> bool:
        """Check if X402 is properly configured."""
        return settings.x402_enabled and self._account is not None
    
    async def discover_endpoint(self, url: str) -> X402DiscoveryResult:
        """
        Probe an endpoint to discover X402 payment requirements.
        
        This sends a request without payment headers to trigger a 402 response
        with payment requirements.
        """
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                # Send request without payment to trigger 402
                response = await client.get(url)
                
                if response.status_code == 402:
                    # Parse X402 payment requirements from response
                    try:
                        data = response.json()
                        accepts = data.get("accepts", [])
                        
                        # Extract payment info from first accepted payment method
                        pay_to_address = None
                        price = None
                        
                        if accepts:
                            first_accept = accepts[0]
                            pay_to_address = first_accept.get("payTo") or first_accept.get("pay_to_address")
                            
                            # Try to get price
                            max_amount = first_accept.get("maxAmountRequired") or first_accept.get("amount")
                            if max_amount:
                                # Convert to readable price (assuming USD cents)
                                price = f"${float(max_amount) / 100:.2f}" if isinstance(max_amount, (int, float)) else str(max_amount)
                        
                        return X402DiscoveryResult(
                            success=True,
                            is_x402=True,
                            pay_to_address=pay_to_address,
                            price=price,
                            accepts=accepts
                        )
                    except json.JSONDecodeError:
                        return X402DiscoveryResult(
                            success=True,
                            is_x402=True,
                            error="Could not parse payment requirements"
                        )
                
                elif response.status_code == 200:
                    # Endpoint doesn't require payment
                    return X402DiscoveryResult(
                        success=True,
                        is_x402=False,
                        error="Endpoint does not require X402 payment"
                    )
                else:
                    return X402DiscoveryResult(
                        success=False,
                        is_x402=False,
                        error=f"Endpoint returned status {response.status_code}"
                    )
                    
        except httpx.TimeoutException:
            return X402DiscoveryResult(
                success=False,
                error="Request timed out"
            )
        except httpx.RequestError as e:
            return X402DiscoveryResult(
                success=False,
                error=f"Request failed: {str(e)}"
            )
        except Exception as e:
            return X402DiscoveryResult(
                success=False,
                error=f"Discovery failed: {str(e)}"
            )
    
    async def chat(
        self,
        endpoint_url: str,
        message: str,
        conversation_id: Optional[str] = None,
        method: str = "POST",
        query_params: Optional[Dict[str, Any]] = None
    ) -> X402PaymentResult:
        """
        Send a message to an X402-protected AI agent endpoint.
        
        This uses the x402 client library to handle the payment flow automatically.
        Supports both AIXBT-style (messages array) and simple message format.
        
        Args:
            endpoint_url: The X402 protected endpoint
            message: Message content (for POST) or main query (for GET)
            conversation_id: Optional conversation context ID
            method: HTTP method - "GET" or "POST"
            query_params: Optional query parameters for GET requests
        """
        if not self.is_configured():
            return X402PaymentResult(
                success=False,
                error="X402 wallet not configured. Set KYRA_PRIVATE_KEY environment variable."
            )
        
        try:
            # Import x402 client
            from x402.clients.httpx import x402HttpxClient
            
            is_aixbt = "aixbt" in endpoint_url.lower()
            is_get = method.upper() == "GET"
            
            # Use X402 client which handles 402 responses and payments automatically
            async with x402HttpxClient(account=self._account, timeout=60.0) as client:
                if is_get:
                    # For GET requests, pass message as query param if no query_params provided
                    params = query_params or {}
                    if not params:
                        # Default behavior: if user provided a message, pass it as 'name' filter; otherwise no filter
                        params = {"name": message} if message else {}
                    
                    response = await client.get(
                        endpoint_url,
                        params=params
                    )
                else:
                    # Prepare request payload for POST
                    # AIXBT expects: { messages: [{ role: "user", content: "..." }] }
                    # Other agents might expect: { message: "..." }
                    if is_aixbt:
                        payload = {
                            "messages": [
                                {"role": "user", "content": message}
                            ]
                        }
                    else:
                        payload = {
                            "message": message,
                        }
                        if conversation_id:
                            payload["conversation_id"] = conversation_id
                    
                    response = await client.post(
                        endpoint_url,
                        json=payload,
                        headers={"Content-Type": "application/json"}
                    )
                
                # Check for payment response header
                payment_response_header = response.headers.get("X-PAYMENT-RESPONSE")
                payment_made = payment_response_header is not None
                
                # Parse payment details if available
                amount_paid = None
                transaction_hash = None
                
                if payment_response_header:
                    try:
                        import base64
                        payment_data = json.loads(base64.b64decode(payment_response_header))
                        transaction_hash = payment_data.get("transaction_hash") or payment_data.get("txHash")
                        amount_paid = payment_data.get("amount")
                    except Exception:
                        pass
                
                if response.status_code == 200:
                    # Parse response
                    try:
                        data = response.json()
                        # If it's a GET request and we received a dict, return a JSON string to ease frontend rendering
                        if is_get and isinstance(data, dict):
                            response_text = json.dumps(data)
                        else:
                            # AIXBT response format: { status: 200, data: { text: "..." } }
                            # Or simple format: { response: "..." } or { message: "..." }
                            if isinstance(data, dict):
                                if "data" in data and isinstance(data["data"], dict):
                                    response_text = data["data"].get("text") or data["data"].get("message") or str(data["data"])
                                else:
                                    response_text = data.get("response") or data.get("message") or data.get("content") or data.get("text") or str(data)
                            else:
                                response_text = str(data)
                    except json.JSONDecodeError:
                        response_text = response.text
                    
                    return X402PaymentResult(
                        success=True,
                        response=response_text,
                        payment_made=payment_made,
                        amount_paid=amount_paid,
                        transaction_hash=transaction_hash
                    )
                else:
                    # Check for refund in error response (AIXBT auto-refunds on 404/500)
                    error_detail = response.text[:500]
                    try:
                        error_data = response.json()
                        if isinstance(error_data, dict):
                            if "data" in error_data and "refund" in error_data.get("data", {}):
                                refund = error_data["data"]["refund"]
                                if refund.get("successful"):
                                    error_detail = f"{error_data.get('error', 'Error')}: Refund issued (tx: {refund.get('transactionHash', 'unknown')[:10]}...)"
                                else:
                                    error_detail = error_data.get("error") or error_detail
                            else:
                                error_detail = error_data.get("error") or error_data.get("message") or error_detail
                    except:
                        pass
                    
                    return X402PaymentResult(
                        success=False,
                        error=f"Request failed with status {response.status_code}: {error_detail}"
                    )
                    
        except ImportError:
            return X402PaymentResult(
                success=False,
                error="x402 package not installed. Run: pip install x402"
            )
        except Exception as e:
            return X402PaymentResult(
                success=False,
                error=f"Chat request failed: {str(e)}"
            )
    
    async def test_connection(self, endpoint_url: str) -> X402PaymentResult:
        """
        Test connection to an X402 endpoint without making a payment.
        
        This probes the endpoint to verify it's accessible and X402-enabled.
        """
        discovery = await self.discover_endpoint(endpoint_url)
        
        if discovery.success and discovery.is_x402:
            return X402PaymentResult(
                success=True,
                response=f"X402 endpoint verified. Price: {discovery.price or 'unknown'}, Pay to: {discovery.pay_to_address or 'unknown'}"
            )
        elif discovery.success and not discovery.is_x402:
            return X402PaymentResult(
                success=True,
                response="Endpoint accessible but does not require X402 payment"
            )
        else:
            return X402PaymentResult(
                success=False,
                error=discovery.error or "Connection test failed"
            )


# Global service instance
_x402_service: Optional[X402Service] = None


def get_x402_service() -> X402Service:
    """Get or create the X402 service instance."""
    global _x402_service
    if _x402_service is None:
        _x402_service = X402Service()
    return _x402_service


def reload_x402_service() -> X402Service:
    """Reload X402 service (e.g., after config change)."""
    global _x402_service
    _x402_service = X402Service()
    return _x402_service

