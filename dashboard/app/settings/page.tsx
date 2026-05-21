'use client';

import { useState, useEffect } from 'react';
import { 
  fetchConfig, 
  fetchProviders, 
  fetchModelsByProvider, 
  testModel, 
  reloadConfig,
  fetchX402WalletInfo,
  AppConfig,
  ProviderInfo,
  ModelInfo,
  X402WalletInfo
} from '@/lib/api';
import { Button } from '@/components/ui/button';
import { 
  Settings, 
  Key, 
  CheckCircle, 
  XCircle, 
  RefreshCw, 
  Cpu, 
  Zap,
  Server,
  ChevronDown,
  ChevronRight,
  Play,
  Loader2,
  AlertCircle,
  Wallet,
  ExternalLink,
  Copy
} from 'lucide-react';

export default function SettingsPage() {
  const [config, setConfig] = useState<AppConfig | null>(null);
  const [providers, setProviders] = useState<ProviderInfo[]>([]);
  const [modelsByProvider, setModelsByProvider] = useState<Record<string, ModelInfo[]>>({});
  const [expandedProviders, setExpandedProviders] = useState<Set<string>>(new Set());
  const [testingModel, setTestingModel] = useState<string | null>(null);
  const [testResults, setTestResults] = useState<Record<string, { success: boolean; message: string }>>({});
  const [loading, setLoading] = useState(true);
  const [reloading, setReloading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [walletInfo, setWalletInfo] = useState<X402WalletInfo | null>(null);
  const [copiedAddress, setCopiedAddress] = useState(false);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const [configData, providersData, modelsData, walletData] = await Promise.all([
        fetchConfig(),
        fetchProviders(),
        fetchModelsByProvider(),
        fetchX402WalletInfo().catch(() => null)
      ]);
      
      setConfig(configData);
      setProviders(providersData.providers);
      setModelsByProvider(modelsData.providers);
      setWalletInfo(walletData);
      
      // Auto-expand configured providers
      const configured = new Set(configData.configured_providers);
      setExpandedProviders(configured);
    } catch (err: any) {
      setError(err.message || 'Failed to load settings');
    } finally {
      setLoading(false);
    }
  };
  
  const copyAddress = () => {
    if (walletInfo?.address) {
      navigator.clipboard.writeText(walletInfo.address);
      setCopiedAddress(true);
      setTimeout(() => setCopiedAddress(false), 2000);
    }
  };

  const handleReload = async () => {
    try {
      setReloading(true);
      await reloadConfig();
      await loadData();
    } catch (err: any) {
      setError(err.message || 'Failed to reload config');
    } finally {
      setReloading(false);
    }
  };

  const handleTestModel = async (modelId: string) => {
    try {
      setTestingModel(modelId);
      const result = await testModel(modelId);
      setTestResults(prev => ({
        ...prev,
        [modelId]: {
          success: result.success,
          message: result.success ? `Response: "${result.response}"` : result.error || 'Unknown error'
        }
      }));
    } catch (err: any) {
      setTestResults(prev => ({
        ...prev,
        [modelId]: { success: false, message: err.message }
      }));
    } finally {
      setTestingModel(null);
    }
  };

  const toggleProvider = (provider: string) => {
    setExpandedProviders(prev => {
      const next = new Set(prev);
      if (next.has(provider)) {
        next.delete(provider);
      } else {
        next.add(provider);
      }
      return next;
    });
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="flex items-center gap-3 text-zinc-400">
          <Loader2 className="w-5 h-5 animate-spin" />
          Loading settings...
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-zinc-100 flex items-center gap-3">
            <Settings className="w-7 h-7 text-violet-400" />
            Settings
          </h1>
          <p className="text-zinc-500 mt-1">Configure API keys and model preferences</p>
        </div>
        <Button
          onClick={handleReload}
          disabled={reloading}
          variant="outline"
          className="border-zinc-700 bg-zinc-800/50 hover:bg-zinc-700/50"
        >
          {reloading ? (
            <Loader2 className="w-4 h-4 mr-2 animate-spin" />
          ) : (
            <RefreshCw className="w-4 h-4 mr-2" />
          )}
          Reload Config
        </Button>
      </div>

      {error && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-4 flex items-center gap-3 text-red-400">
          <AlertCircle className="w-5 h-5" />
          {error}
        </div>
      )}

      {/* Server Configuration */}
      {config && (
        <div className="bg-zinc-900/50 border border-zinc-800 rounded-xl p-6">
          <h2 className="text-lg font-semibold text-zinc-100 flex items-center gap-2 mb-4">
            <Server className="w-5 h-5 text-blue-400" />
            Server Configuration
          </h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="bg-zinc-800/50 rounded-lg p-3">
              <div className="text-xs text-zinc-500 uppercase tracking-wide">Host</div>
              <div className="text-zinc-200 font-mono mt-1">{config.host}:{config.port}</div>
            </div>
            <div className="bg-zinc-800/50 rounded-lg p-3">
              <div className="text-xs text-zinc-500 uppercase tracking-wide">Default Model</div>
              <div className="text-zinc-200 font-mono mt-1 text-sm truncate" title={config.default_model}>
                {config.default_model.split('/').pop()}
              </div>
            </div>
            <div className="bg-zinc-800/50 rounded-lg p-3">
              <div className="text-xs text-zinc-500 uppercase tracking-wide">Max Workers</div>
              <div className="text-zinc-200 font-mono mt-1">{config.max_workers}</div>
            </div>
            <div className="bg-zinc-800/50 rounded-lg p-3">
              <div className="text-xs text-zinc-500 uppercase tracking-wide">Task Timeout</div>
              <div className="text-zinc-200 font-mono mt-1">{config.task_timeout}s</div>
            </div>
          </div>
        </div>
      )}

      {/* X402 Wallet Configuration */}
      <div className="bg-zinc-900/50 border border-zinc-800 rounded-xl p-6">
        <h2 className="text-lg font-semibold text-zinc-100 flex items-center gap-2 mb-4">
          <Wallet className="w-5 h-5 text-orange-400" />
          X402 Payment Wallet
        </h2>
        <p className="text-zinc-500 text-sm mb-4">
          Configure an Ethereum wallet to enable payments to X402-enabled AI agents. The wallet private key is stored securely as an environment variable.
        </p>
        
        {walletInfo ? (
          <div className="space-y-4">
            {/* Status Card */}
            <div className={`rounded-lg p-4 border ${
              walletInfo.configured 
                ? 'bg-emerald-500/10 border-emerald-500/30' 
                : 'bg-zinc-800/50 border-zinc-700/50'
            }`}>
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2">
                  {walletInfo.configured ? (
                    <>
                      <CheckCircle className="w-5 h-5 text-emerald-400" />
                      <span className="font-medium text-emerald-400">Wallet Configured</span>
                    </>
                  ) : (
                    <>
                      <XCircle className="w-5 h-5 text-zinc-500" />
                      <span className="font-medium text-zinc-400">Wallet Not Configured</span>
                    </>
                  )}
                </div>
                {walletInfo.enabled ? (
                  <span className="text-xs bg-emerald-500/20 text-emerald-400 px-2 py-1 rounded">
                    X402 Enabled
                  </span>
                ) : (
                  <span className="text-xs bg-zinc-700/50 text-zinc-500 px-2 py-1 rounded">
                    X402 Disabled
                  </span>
                )}
              </div>
              
              {walletInfo.configured && walletInfo.address && (
                <div className="mt-3">
                  <div className="text-xs text-zinc-500 uppercase tracking-wide mb-1">Wallet Address</div>
                  <div className="flex items-center gap-2">
                    <code className="flex-1 text-sm font-mono text-zinc-200 bg-zinc-900/50 px-3 py-2 rounded truncate">
                      {walletInfo.address}
                    </code>
                    <Button
                      size="sm"
                      variant="outline"
                      className="border-zinc-700 bg-zinc-800/50 hover:bg-zinc-700/50"
                      onClick={copyAddress}
                    >
                      {copiedAddress ? (
                        <CheckCircle className="w-4 h-4 text-emerald-400" />
                      ) : (
                        <Copy className="w-4 h-4" />
                      )}
                    </Button>
                    <a
                      href={`https://etherscan.io/address/${walletInfo.address}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="p-2 rounded border border-zinc-700 bg-zinc-800/50 hover:bg-zinc-700/50 transition-colors"
                    >
                      <ExternalLink className="w-4 h-4 text-zinc-400" />
                    </a>
                  </div>
                </div>
              )}
            </div>
            
            {/* Setup Instructions */}
            {!walletInfo.configured && (
              <div className="bg-zinc-800/30 rounded-lg p-4">
                <div className="text-sm text-zinc-400 mb-3">To enable X402 payments, set your wallet private key:</div>
                <div className="bg-zinc-900/50 rounded p-3 font-mono text-xs text-zinc-300 overflow-x-auto">
                  export KYRA_PRIVATE_KEY=0x...your_private_key...
                </div>
                <p className="text-xs text-zinc-500 mt-3">
                  <strong className="text-amber-400">Security Note:</strong> Never share your private key. Store it securely and consider using a dedicated wallet for X402 payments with limited funds.
                </p>
              </div>
            )}
            
            {/* Link to X402 Agents */}
            <div className="flex items-center justify-between p-3 bg-zinc-800/30 rounded-lg border border-zinc-700/30">
              <div className="text-sm text-zinc-400">
                Browse and interact with X402-enabled AI agents
              </div>
              <a 
                href="/x402" 
                className="text-sm text-violet-400 hover:text-violet-300 flex items-center gap-1"
              >
                Go to X402 Agents
                <ExternalLink className="w-3 h-3" />
              </a>
            </div>
          </div>
        ) : (
          <div className="text-zinc-500 text-sm">
            Unable to fetch wallet configuration. X402 feature may not be available.
          </div>
        )}
      </div>

      {/* ERC-8004 Deployment Configuration */}
      {config?.erc8004 && (
        <div className="bg-zinc-900/50 border border-zinc-800 rounded-xl p-6">
          <h2 className="text-lg font-semibold text-zinc-100 flex items-center gap-2 mb-4">
            <Server className="w-5 h-5 text-blue-400" />
            ERC-8004 On-Chain Deployment
          </h2>
          <p className="text-zinc-500 text-sm mb-4">
            Configure blockchain RPC endpoints and IPFS settings for deploying agents on-chain using the ERC-8004 protocol.
          </p>
          
          <div className="space-y-4">
            {/* Status Card */}
            <div className={`rounded-lg p-4 border ${
              config.erc8004.configured 
                ? 'bg-emerald-500/10 border-emerald-500/30' 
                : 'bg-zinc-800/50 border-zinc-700/50'
            }`}>
              <div className="flex items-center gap-2 mb-3">
                {config.erc8004.configured ? (
                  <>
                    <CheckCircle className="w-5 h-5 text-emerald-400" />
                    <span className="font-medium text-emerald-400">Deployment Wallet Configured</span>
                  </>
                ) : (
                  <>
                    <XCircle className="w-5 h-5 text-zinc-500" />
                    <span className="font-medium text-zinc-400">Deployment Wallet Not Configured</span>
                  </>
                )}
              </div>
              
              {config.erc8004.wallet_address && (
                <div className="mt-3">
                  <div className="text-xs text-zinc-500 uppercase tracking-wide mb-1">Deployer Address</div>
                  <code className="block text-sm font-mono text-zinc-200 bg-zinc-900/50 px-3 py-2 rounded truncate">
                    {config.erc8004.wallet_address}
                  </code>
                </div>
              )}
            </div>

            {/* RPC Configuration */}
            <div className="bg-zinc-800/30 rounded-lg p-4">
              <div className="text-sm font-medium text-zinc-300 mb-3">RPC Endpoints</div>
              <div className="space-y-2">
                <div>
                  <div className="text-xs text-zinc-500 uppercase tracking-wide mb-1">ETH Sepolia</div>
                  <code className="block text-xs font-mono text-zinc-300 bg-zinc-900/50 px-3 py-2 rounded truncate">
                    {config.erc8004.rpc.eth_sepolia || 'Not configured'}
                  </code>
                </div>
                <div>
                  <div className="text-xs text-zinc-500 uppercase tracking-wide mb-1">Base Sepolia</div>
                  <code className="block text-xs font-mono text-zinc-300 bg-zinc-900/50 px-3 py-2 rounded truncate">
                    {config.erc8004.rpc.base_sepolia || 'Not configured'}
                  </code>
                </div>
              </div>
            </div>

            {/* IPFS Configuration */}
            <div className="bg-zinc-800/30 rounded-lg p-4">
              <div className="flex items-center justify-between mb-3">
                <div className="text-sm font-medium text-zinc-300">IPFS Metadata Storage</div>
                {config.erc8004.ipfs.configured ? (
                  <span className="text-xs bg-emerald-500/20 text-emerald-400 px-2 py-1 rounded">
                    Configured
                  </span>
                ) : (
                  <span className="text-xs bg-zinc-700/50 text-zinc-500 px-2 py-1 rounded">
                    Not Configured
                  </span>
                )}
              </div>
              <div className="space-y-2">
                <div>
                  <div className="text-xs text-zinc-500 uppercase tracking-wide mb-1">Upload API</div>
                  <code className="block text-xs font-mono text-zinc-300 bg-zinc-900/50 px-3 py-2 rounded truncate">
                    {config.erc8004.ipfs.api_url}
                  </code>
                </div>
                <div>
                  <div className="text-xs text-zinc-500 uppercase tracking-wide mb-1">Gateway Template</div>
                  <code className="block text-xs font-mono text-zinc-300 bg-zinc-900/50 px-3 py-2 rounded truncate">
                    {config.erc8004.ipfs.gateway_template}
                  </code>
                </div>
              </div>
            </div>

            {/* Setup Instructions */}
            {!config.erc8004.configured && (
              <div className="bg-zinc-800/30 rounded-lg p-4">
                <div className="text-sm text-zinc-400 mb-3">To enable ERC-8004 deployment, configure:</div>
                <div className="bg-zinc-900/50 rounded p-3 font-mono text-xs text-zinc-300 overflow-x-auto space-y-1">
                  <div># Deployer wallet (uses same key as X402)</div>
                  <div>export KYRA_PRIVATE_KEY=0x...your_private_key...</div>
                  <div className="mt-2"># IPFS Upload (Pinata JWT)</div>
                  <div>export KYRA_IPFS_API_TOKEN=eyJ...</div>
                  <div className="mt-2"># Optional: Custom RPC URLs</div>
                  <div>export KYRA_ETH_SEPOLIA_RPC=https://...</div>
                  <div>export KYRA_BASE_SEPOLIA_RPC=https://...</div>
                </div>
                <p className="text-xs text-zinc-500 mt-3">
                  <strong className="text-blue-400">Note:</strong> Default public RPCs are provided. For production use, consider using dedicated RPC endpoints.
                </p>
              </div>
            )}

            {/* Link to Agents Page */}
            <div className="flex items-center justify-between p-3 bg-zinc-800/30 rounded-lg border border-zinc-700/30">
              <div className="text-sm text-zinc-400">
                Deploy agents on-chain with one click
              </div>
              <a 
                href="/agents" 
                className="text-sm text-blue-400 hover:text-blue-300 flex items-center gap-1"
              >
                Go to Agents
                <ExternalLink className="w-3 h-3" />
              </a>
            </div>
          </div>
        </div>
      )}

      {/* API Key Status */}
      <div className="bg-zinc-900/50 border border-zinc-800 rounded-xl p-6">
        <h2 className="text-lg font-semibold text-zinc-100 flex items-center gap-2 mb-4">
          <Key className="w-5 h-5 text-amber-400" />
          API Key Status
        </h2>
        <p className="text-zinc-500 text-sm mb-4">
          Set API keys via environment variables to enable providers. Restart the server or click "Reload Config" after setting new keys.
        </p>
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
          {providers.map(provider => (
            <div 
              key={provider.name}
              className={`rounded-lg p-3 border ${
                provider.configured 
                  ? 'bg-emerald-500/10 border-emerald-500/30' 
                  : 'bg-zinc-800/50 border-zinc-700/50'
              }`}
            >
              <div className="flex items-center justify-between">
                <span className={`font-medium ${provider.configured ? 'text-emerald-400' : 'text-zinc-400'}`}>
                  {provider.name}
                </span>
                {provider.configured ? (
                  <CheckCircle className="w-4 h-4 text-emerald-400" />
                ) : (
                  <XCircle className="w-4 h-4 text-zinc-500" />
                )}
              </div>
              <div className="text-xs text-zinc-500 mt-1 font-mono truncate" title={provider.env_var}>
                {provider.env_var}
              </div>
              <div className="text-xs text-zinc-500 mt-1">
                {provider.model_count} models
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Available Models */}
      <div className="bg-zinc-900/50 border border-zinc-800 rounded-xl p-6">
        <h2 className="text-lg font-semibold text-zinc-100 flex items-center gap-2 mb-4">
          <Cpu className="w-5 h-5 text-violet-400" />
          Available Models
        </h2>
        <p className="text-zinc-500 text-sm mb-4">
          Models are available based on your configured API keys. Click on a provider to see available models.
        </p>
        
        <div className="space-y-3">
          {providers.filter(p => p.configured).map(provider => (
            <div key={provider.name} className="border border-zinc-700/50 rounded-lg overflow-hidden">
              {/* Provider Header */}
              <button
                onClick={() => toggleProvider(provider.name)}
                className="w-full flex items-center justify-between p-4 bg-zinc-800/30 hover:bg-zinc-800/50 transition-colors"
              >
                <div className="flex items-center gap-3">
                  {expandedProviders.has(provider.name) ? (
                    <ChevronDown className="w-4 h-4 text-zinc-400" />
                  ) : (
                    <ChevronRight className="w-4 h-4 text-zinc-400" />
                  )}
                  <span className="font-medium text-zinc-200">{provider.name}</span>
                  <span className="text-xs text-zinc-500 bg-zinc-700/50 px-2 py-0.5 rounded">
                    {provider.model_count} models
                  </span>
                </div>
                <CheckCircle className="w-4 h-4 text-emerald-400" />
              </button>
              
              {/* Models List */}
              {expandedProviders.has(provider.name) && modelsByProvider[provider.name] && (
                <div className="p-3 space-y-2 bg-zinc-900/30">
                  {modelsByProvider[provider.name].map(model => (
                    <div 
                      key={model.id}
                      className="flex items-center justify-between p-3 bg-zinc-800/50 rounded-lg"
                    >
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2">
                          <span className="font-medium text-zinc-200">{model.name}</span>
                          <span className="text-xs text-zinc-500 bg-zinc-700/50 px-2 py-0.5 rounded">
                            {model.provider}
                          </span>
                        </div>
                        <div className="text-xs text-zinc-500 font-mono mt-1 truncate" title={model.id}>
                          {model.id}
                        </div>
                        <div className="text-xs text-zinc-500 mt-1">
                          Context: {model.context.toLocaleString()} tokens
                        </div>
                      </div>
                      <div className="flex items-center gap-2 ml-4">
                        {testResults[model.id] && (
                          <div className={`text-xs px-2 py-1 rounded ${
                            testResults[model.id].success 
                              ? 'bg-emerald-500/20 text-emerald-400' 
                              : 'bg-red-500/20 text-red-400'
                          }`}>
                            {testResults[model.id].success ? 'Working' : 'Failed'}
                          </div>
                        )}
                        <Button
                          size="sm"
                          variant="outline"
                          className="border-zinc-700 bg-zinc-800/50 hover:bg-zinc-700/50"
                          onClick={() => handleTestModel(model.id)}
                          disabled={testingModel === model.id}
                        >
                          {testingModel === model.id ? (
                            <Loader2 className="w-3 h-3 animate-spin" />
                          ) : (
                            <Play className="w-3 h-3" />
                          )}
                          <span className="ml-1">Test</span>
                        </Button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
          
          {/* Unconfigured Providers */}
          {providers.filter(p => !p.configured).length > 0 && (
            <div className="mt-6">
              <h3 className="text-sm font-medium text-zinc-400 mb-3">Unconfigured Providers</h3>
              <div className="space-y-2">
                {providers.filter(p => !p.configured).map(provider => (
                  <div 
                    key={provider.name}
                    className="flex items-center justify-between p-3 bg-zinc-800/30 rounded-lg border border-zinc-700/30"
                  >
                    <div className="flex items-center gap-3">
                      <XCircle className="w-4 h-4 text-zinc-500" />
                      <span className="text-zinc-400">{provider.name}</span>
                      <span className="text-xs text-zinc-600">
                        {provider.model_count} models available
                      </span>
                    </div>
                    <code className="text-xs text-zinc-500 bg-zinc-900/50 px-2 py-1 rounded">
                      {provider.env_var}
                    </code>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Quick Setup Guide */}
      <div className="bg-zinc-900/50 border border-zinc-800 rounded-xl p-6">
        <h2 className="text-lg font-semibold text-zinc-100 flex items-center gap-2 mb-4">
          <Zap className="w-5 h-5 text-yellow-400" />
          Quick Setup Guide
        </h2>
        <div className="space-y-4 text-sm text-zinc-400">
          <p>To enable additional LLM providers, set the corresponding environment variables:</p>
          <div className="bg-zinc-800/50 rounded-lg p-4 font-mono text-xs overflow-x-auto">
            <pre className="text-zinc-300">{`# OpenRouter (Recommended - access to 100+ models)
export KYRA_OPENROUTER_API_KEY=sk-or-v1-...

# Direct Provider Access
export KYRA_OPENAI_API_KEY=sk-...
export KYRA_ANTHROPIC_API_KEY=sk-ant-...
export KYRA_XAI_API_KEY=sk-xai-...
export KYRA_DEEPSEEK_API_KEY=sk-deepseek-...
export KYRA_GOOGLE_API_KEY=...

# Local Models (Ollama)
export KYRA_OLLAMA_BASE_URL=http://localhost:11434`}</pre>
          </div>
          <p>
            After setting environment variables, restart the server or click "Reload Config" above.
          </p>
          <p className="text-zinc-500">
            <strong className="text-zinc-400">Tip:</strong> OpenRouter provides access to 100+ models with a single API key, 
            making it the easiest way to get started.
          </p>
        </div>
      </div>
    </div>
  );
}

