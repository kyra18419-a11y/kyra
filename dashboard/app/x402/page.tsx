'use client';

import { useState, useEffect, useRef } from 'react';
import { 
  fetchX402WalletInfo,
  fetchX402Agents,
  fetchX402Presets,
  fetchX402PresetCategories,
  installX402Preset,
  uninstallX402Preset,
  deleteX402Agent,
  createX402Agent,
  chatWithX402Agent,
  testX402AgentConnection,
  discoverX402Endpoint,
  X402WalletInfo,
  X402Agent,
  X402Preset,
  X402PresetCategory,
  X402ChatResponse
} from '@/lib/api';
import { Button } from '@/components/ui/button';
import { 
  Wallet,
  Bot,
  MessageSquare,
  Search,
  Plus,
  Trash2,
  ExternalLink,
  CheckCircle,
  XCircle,
  Loader2,
  AlertCircle,
  Send,
  X,
  Play,
  DollarSign,
  Zap,
  Globe,
  Code,
  FileText,
  BarChart,
  Landmark,
  BookOpen,
  Megaphone,
  Database,
  CircleDollarSign,
  Bug,
  Workflow,
  Coins,
  FlaskConical,
  Shield,
  Layers,
  Cpu,
  TrendingUp,
  Network,
  Newspaper,
  LineChart
} from 'lucide-react';

// Icon mapping for presets
const iconMap: Record<string, any> = {
  MessageSquare,
  Search,
  Code,
  FileText,
  BarChart,
  Landmark,
  BookOpen,
  Megaphone,
  Database,
  CircleDollarSign,
  Bug,
  Workflow,
  Coins,
  Bot,
  Zap,
  Globe,
  FlaskConical,
  Shield,
  Layers,
  Cpu,
  TrendingUp,
  Network,
  Newspaper,
  LineChart,
};

const getIcon = (iconName: string) => {
  return iconMap[iconName] || Bot;
};

export default function X402Page() {
  // State
  const [walletInfo, setWalletInfo] = useState<X402WalletInfo | null>(null);
  const [agents, setAgents] = useState<X402Agent[]>([]);
  const [presets, setPresets] = useState<X402Preset[]>([]);
  const [categories, setCategories] = useState<X402PresetCategory[]>([]);
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  
  // Chat state
  const [chatAgent, setChatAgent] = useState<X402Agent | null>(null);
  const [chatMessages, setChatMessages] = useState<Array<{ role: 'user' | 'assistant'; content: string; payment?: string }>>([]);
  const [chatInput, setChatInput] = useState('');
  const [chatLoading, setChatLoading] = useState(false);
  const [getResults, setGetResults] = useState<any>(null);
  const chatEndRef = useRef<HTMLDivElement>(null);
  
  // Add agent modal state
  const [showAddModal, setShowAddModal] = useState(false);
  const [newAgentUrl, setNewAgentUrl] = useState('');
  const [newAgentName, setNewAgentName] = useState('');
  const [discovering, setDiscovering] = useState(false);
  const [discoveredInfo, setDiscoveredInfo] = useState<any>(null);
  
  // Action states
  const [installingPreset, setInstallingPreset] = useState<string | null>(null);
  const [uninstallingPreset, setUninstallingPreset] = useState<string | null>(null);
  const [testingAgent, setTestingAgent] = useState<string | null>(null);
  const [testResults, setTestResults] = useState<Record<string, { success: boolean; message: string }>>({});

  useEffect(() => {
    loadData();
  }, [selectedCategory, searchQuery]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [chatMessages]);

  const loadData = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const [walletData, agentsData, presetsData, categoriesData] = await Promise.all([
        fetchX402WalletInfo().catch(() => null),
        fetchX402Agents(),
        fetchX402Presets({ category: selectedCategory || undefined, search: searchQuery || undefined }),
        fetchX402PresetCategories()
      ]);
      
      setWalletInfo(walletData);
      setAgents(agentsData.items);
      setPresets(presetsData.items);
      setCategories(categoriesData.categories);
    } catch (err: any) {
      setError(err.message || 'Failed to load data');
    } finally {
      setLoading(false);
    }
  };

  const handleInstallPreset = async (presetId: string) => {
    try {
      setInstallingPreset(presetId);
      const result = await installX402Preset(presetId);
      if (result.success) {
        await loadData();
      } else {
        setError(result.message);
      }
    } catch (err: any) {
      setError(err.message);
    } finally {
      setInstallingPreset(null);
    }
  };

  const handleUninstallPreset = async (presetId: string) => {
    try {
      setUninstallingPreset(presetId);
      await uninstallX402Preset(presetId);
      await loadData();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setUninstallingPreset(null);
    }
  };

  const handleDeleteAgent = async (agentId: string) => {
    if (!confirm('Are you sure you want to delete this agent?')) return;
    try {
      await deleteX402Agent(agentId);
      await loadData();
      if (chatAgent?.id === agentId) {
        setChatAgent(null);
        setChatMessages([]);
      }
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handleTestAgent = async (agentId: string) => {
    try {
      setTestingAgent(agentId);
      const result = await testX402AgentConnection(agentId);
      setTestResults(prev => ({
        ...prev,
        [agentId]: { success: result.success, message: result.message || result.error || '' }
      }));
    } catch (err: any) {
      setTestResults(prev => ({
        ...prev,
        [agentId]: { success: false, message: err.message }
      }));
    } finally {
      setTestingAgent(null);
    }
  };

  const handleDiscoverEndpoint = async () => {
    if (!newAgentUrl) return;
    try {
      setDiscovering(true);
      const result = await discoverX402Endpoint(newAgentUrl);
      setDiscoveredInfo(result);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setDiscovering(false);
    }
  };

  const handleAddAgent = async () => {
    if (!newAgentUrl || !newAgentName) return;
    try {
      await createX402Agent({
        name: newAgentName,
        endpoint_url: newAgentUrl,
        pay_to_address: discoveredInfo?.pay_to_address,
        price: discoveredInfo?.price || '$0.01',
      });
      setShowAddModal(false);
      setNewAgentUrl('');
      setNewAgentName('');
      setDiscoveredInfo(null);
      await loadData();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const openChat = (agent: X402Agent) => {
    setChatAgent(agent);
    setChatMessages([]);
    setGetResults(null);
  };

  const closeChat = () => {
    setChatAgent(null);
    setChatMessages([]);
    setChatInput('');
    setGetResults(null);
  };

  const handleSendMessage = async () => {
    if (!chatAgent || chatLoading) return;
    const isGet = (chatAgent.method || '').toUpperCase() === 'GET';
    const message = isGet ? chatInput : chatInput.trim();
    if (!message && !isGet) return;

    setChatInput('');
    setChatMessages(prev => [...prev, { role: 'user', content: message || '(no query)' }]);
    setGetResults(null);
    setChatLoading(true);
    
    try {
      const response = await chatWithX402Agent(chatAgent.id, message);
      if (response.success) {
        // For GET agents, try to parse structured results and render separately
        if (isGet) {
          const tryParse = (text?: string) => {
            if (!text) return null;
            try {
              return JSON.parse(text);
            } catch {
              // Attempt to normalize single quotes to double quotes for Python-style repr
              try {
                const normalized = text.replace(/'/g, '"');
                return JSON.parse(normalized);
              } catch {
                return text;
              }
            }
          };
          const parsed = tryParse(response.response);
          setGetResults(parsed ?? response.response ?? 'No response');
          if (!parsed || typeof parsed === 'string') {
            setChatMessages(prev => [...prev, { 
              role: 'assistant', 
              content: response.response || 'No response',
              payment: response.payment_made ? response.amount_paid : undefined
            }]);
          }
        } else {
          // For POST, if the response is JSON, pretty-print it
          const tryParse = (text?: string) => {
            if (!text) return null;
            try {
              return JSON.parse(text);
            } catch {
              try {
                const normalized = text.replace(/'/g, '"');
                return JSON.parse(normalized);
              } catch {
                return null;
              }
            }
          };
          const parsed = tryParse(response.response);
          const pretty = parsed && typeof parsed === 'object'
            ? JSON.stringify(parsed, null, 2)
            : response.response;

          setChatMessages(prev => [...prev, { 
            role: 'assistant', 
            content: pretty || 'No response',
            payment: response.payment_made ? response.amount_paid : undefined
          }]);
        }
      } else {
        setChatMessages(prev => [...prev, { 
          role: 'assistant', 
          content: `Error: ${response.error}`
        }]);
      }
    } catch (err: any) {
      setChatMessages(prev => [...prev, { 
        role: 'assistant', 
        content: `Error: ${err.message}`
      }]);
    } finally {
      setChatLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="flex items-center gap-3 text-zinc-400">
          <Loader2 className="w-5 h-5 animate-spin" />
          Loading X402 agents...
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-zinc-100 flex items-center gap-3">
            <Wallet className="w-7 h-7 text-orange-400" />
            X402 Agents
          </h1>
          <p className="text-zinc-500 mt-1">Pay-per-use AI agents with crypto payments</p>
        </div>
        
        {/* Wallet Status Badge */}
        {walletInfo && (
          <div className={`flex items-center gap-3 px-4 py-2 rounded-lg border ${
            walletInfo.configured 
              ? 'bg-emerald-500/10 border-emerald-500/30' 
              : 'bg-zinc-800/50 border-zinc-700/50 text-zinc-400'
          }`}>
            {walletInfo.configured ? (
              <>
                <div className="flex items-center gap-2 text-emerald-400">
                  <CheckCircle className="w-4 h-4" />
                  <span className="text-sm font-mono">
                    {walletInfo.address?.slice(0, 6)}...{walletInfo.address?.slice(-4)}
                  </span>
                </div>
              </>
            ) : (
              <>
                <XCircle className="w-4 h-4" />
                <span className="text-sm">Wallet Not Configured</span>
              </>
            )}
          </div>
        )}
      </div>
      
      {/* Wallet Balances */}
      {walletInfo?.configured && walletInfo.balances && walletInfo.balances.length > 0 && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          {walletInfo.balances.map((balance) => (
            <div 
              key={balance.chain}
              className={`rounded-lg p-4 border ${
                balance.chain.includes('sepolia') 
                  ? 'bg-amber-500/5 border-amber-500/20' 
                  : 'bg-emerald-500/5 border-emerald-500/20'
              }`}
            >
              <div className="flex items-center justify-between mb-1">
                <span className={`text-xs font-medium ${
                  balance.chain.includes('sepolia') ? 'text-amber-400' : 'text-emerald-400'
                }`}>
                  {balance.chain_name}
                </span>
                <span className={`text-xs px-1.5 py-0.5 rounded ${
                  balance.chain.includes('sepolia') 
                    ? 'bg-amber-500/20 text-amber-400' 
                    : 'bg-emerald-500/20 text-emerald-400'
                }`}>
                  {balance.chain.includes('sepolia') ? 'testnet' : 'mainnet'}
                </span>
              </div>
              <div className="flex items-baseline gap-1">
                <span className="text-xl font-bold text-zinc-100">
                  {parseFloat(balance.balance).toFixed(2)}
                </span>
                <span className="text-sm text-zinc-500">{balance.token}</span>
              </div>
              {balance.error && (
                <div className="text-xs text-red-400 mt-1">{balance.error}</div>
              )}
            </div>
          ))}
        </div>
      )}

      {error && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-4 flex items-center gap-3 text-red-400">
          <AlertCircle className="w-5 h-5" />
          {error}
          <button onClick={() => setError(null)} className="ml-auto">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* My Agents Section */}
      <div className="bg-zinc-900/50 border border-zinc-800 rounded-xl p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-zinc-100 flex items-center gap-2">
            <Bot className="w-5 h-5 text-violet-400" />
            My Agents
            <span className="text-xs bg-zinc-700/50 text-zinc-400 px-2 py-0.5 rounded ml-2">
              {agents.length}
            </span>
          </h2>
          <Button
            onClick={() => setShowAddModal(true)}
            className="bg-violet-600 hover:bg-violet-500"
          >
            <Plus className="w-4 h-4 mr-2" />
            Add Agent
          </Button>
        </div>

        {agents.length === 0 ? (
          <div className="text-center py-12 text-zinc-500">
            <Bot className="w-12 h-12 mx-auto mb-3 opacity-50" />
            <p>No agents installed yet</p>
            <p className="text-sm mt-1">Install a preset or add a custom agent to get started</p>
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {agents.map(agent => {
              const IconComponent = getIcon(agent.icon || 'Bot');
              return (
                <div 
                  key={agent.id}
                  className={`rounded-lg border p-4 ${
                    agent.is_enabled 
                      ? 'bg-zinc-800/50 border-zinc-700/50' 
                      : 'bg-zinc-900/50 border-zinc-800/30 opacity-60'
                  }`}
                >
                  <div className="flex items-start justify-between mb-3">
                    <div className="flex items-center gap-3">
                      <div className="p-2 rounded-lg bg-violet-500/20">
                        <IconComponent className="w-5 h-5 text-violet-400" />
                      </div>
                      <div>
                        <h3 className="font-medium text-zinc-200">{agent.name}</h3>
                        <div className="text-xs text-zinc-500 flex items-center gap-2 mt-0.5">
                          <span className="text-emerald-400">{agent.price}</span>
                          {agent.is_preset && (
                            <span className="bg-zinc-700/50 px-1.5 py-0.5 rounded text-zinc-400">preset</span>
                          )}
                        </div>
                      </div>
                    </div>
                    <button
                      onClick={() => handleDeleteAgent(agent.id)}
                      className="p-1 text-zinc-500 hover:text-red-400 transition-colors"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                  
                  {agent.description && (
                    <p className="text-xs text-zinc-500 mb-3 line-clamp-2">{agent.description}</p>
                  )}
                  
                  <div className="text-xs text-zinc-600 mb-3 font-mono truncate" title={agent.endpoint_url}>
                    {agent.endpoint_url}
                  </div>
                  
                  {/* Stats */}
                  <div className="flex items-center gap-4 text-xs text-zinc-500 mb-3">
                    <span>{agent.total_requests} requests</span>
                    <span>${agent.total_spent_usd.toFixed(4)} spent</span>
                  </div>
                  
                  {/* Test Result */}
                  {testResults[agent.id] && (
                    <div className={`text-xs p-2 rounded mb-3 ${
                      testResults[agent.id].success 
                        ? 'bg-emerald-500/10 text-emerald-400' 
                        : 'bg-red-500/10 text-red-400'
                    }`}>
                      {testResults[agent.id].success ? 'Connection OK' : testResults[agent.id].message}
                    </div>
                  )}
                  
                  {/* Actions */}
                  <div className="flex gap-2">
                    <Button
                      size="sm"
                      variant="outline"
                      className="flex-1 border-zinc-700 bg-zinc-800/50 hover:bg-zinc-700/50"
                      onClick={() => handleTestAgent(agent.id)}
                      disabled={testingAgent === agent.id}
                    >
                      {testingAgent === agent.id ? (
                        <Loader2 className="w-3 h-3 animate-spin mr-1" />
                      ) : (
                        <Play className="w-3 h-3 mr-1" />
                      )}
                      Test
                    </Button>
                    <Button
                      size="sm"
                      className="flex-1 bg-violet-600 hover:bg-violet-500"
                      onClick={() => openChat(agent)}
                      disabled={!walletInfo?.configured}
                    >
                      <MessageSquare className="w-3 h-3 mr-1" />
                      Chat
                    </Button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Preset Gallery */}
      <div className="bg-zinc-900/50 border border-zinc-800 rounded-xl p-6">
        <h2 className="text-lg font-semibold text-zinc-100 flex items-center gap-2 mb-4">
          <Zap className="w-5 h-5 text-yellow-400" />
          Preset Gallery
        </h2>
        
        {/* Search and Filters */}
        <div className="flex flex-wrap gap-3 mb-6">
          <div className="relative flex-1 min-w-64">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-zinc-500" />
            <input
              type="text"
              placeholder="Search presets..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-10 pr-4 py-2 bg-zinc-800/50 border border-zinc-700/50 rounded-lg text-zinc-200 placeholder-zinc-500 focus:outline-none focus:border-violet-500/50"
            />
          </div>
          
          <div className="flex gap-2">
            <button
              onClick={() => setSelectedCategory(null)}
              className={`px-3 py-2 rounded-lg text-sm transition-colors ${
                !selectedCategory 
                  ? 'bg-violet-600 text-white' 
                  : 'bg-zinc-800/50 text-zinc-400 hover:bg-zinc-700/50'
              }`}
            >
              All
            </button>
            {categories.map(cat => (
              <button
                key={cat.id}
                onClick={() => setSelectedCategory(cat.id)}
                className={`px-3 py-2 rounded-lg text-sm transition-colors ${
                  selectedCategory === cat.id 
                    ? 'bg-violet-600 text-white' 
                    : 'bg-zinc-800/50 text-zinc-400 hover:bg-zinc-700/50'
                }`}
              >
                {cat.name}
                <span className="ml-1.5 text-xs opacity-70">({cat.count})</span>
              </button>
            ))}
          </div>
        </div>
        
        {/* Presets Grid */}
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {presets.map(preset => {
            const IconComponent = getIcon(preset.icon);
            return (
              <div 
                key={preset.id}
                className={`rounded-lg border p-4 transition-colors ${
                  preset.is_installed 
                    ? 'bg-emerald-500/5 border-emerald-500/30' 
                    : 'bg-zinc-800/30 border-zinc-700/30 hover:border-zinc-600/50'
                }`}
              >
                <div className="flex items-start justify-between mb-3">
                  <div className="flex items-center gap-3">
                    <div className={`p-2 rounded-lg ${
                      preset.is_installed ? 'bg-emerald-500/20' : 'bg-violet-500/20'
                    }`}>
                      <IconComponent className={`w-5 h-5 ${
                        preset.is_installed ? 'text-emerald-400' : 'text-violet-400'
                      }`} />
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <h3 className="font-medium text-zinc-200">{preset.name}</h3>
                        {preset.is_demo && (
                          <span className="text-xs bg-amber-500/20 text-amber-400 px-1.5 py-0.5 rounded">demo</span>
                        )}
                      </div>
                      <div className="text-xs text-zinc-500 flex items-center gap-2 mt-0.5">
                        <span className="text-emerald-400">{preset.price}</span>
                        <span className={`px-1.5 py-0.5 rounded font-mono ${preset.method === 'GET' ? 'bg-blue-500/20 text-blue-400' : 'bg-violet-500/20 text-violet-400'}`}>
                          {preset.method || 'POST'}
                        </span>
                        <span className="bg-zinc-700/50 px-1.5 py-0.5 rounded">{preset.category}</span>
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center gap-1">
                    {preset.docs_url && (
                      <a
                        href={preset.docs_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="p-1 text-zinc-500 hover:text-zinc-300 transition-colors"
                        title="Documentation"
                      >
                        <FileText className="w-4 h-4" />
                      </a>
                    )}
                    {preset.homepage && (
                      <a
                        href={preset.homepage}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="p-1 text-zinc-500 hover:text-zinc-300 transition-colors"
                        title="Homepage"
                      >
                        <ExternalLink className="w-4 h-4" />
                      </a>
                    )}
                  </div>
                </div>
                
                <p className="text-xs text-zinc-500 mb-3 line-clamp-2">{preset.description}</p>
                
                {/* Chain Support */}
                {preset.supported_chains && preset.supported_chains.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 mb-3">
                    {preset.supported_chains.map((chain, idx) => (
                      <span 
                        key={idx} 
                        className={`text-xs px-1.5 py-0.5 rounded flex items-center gap-1 ${
                          chain.network === 'mainnet' 
                            ? 'bg-emerald-500/20 text-emerald-400' 
                            : 'bg-amber-500/20 text-amber-400'
                        }`}
                      >
                        {chain.chain}
                        <span className="opacity-60">({chain.token})</span>
                      </span>
                    ))}
                  </div>
                )}
                
                {/* Tags */}
                <div className="flex flex-wrap gap-1 mb-3">
                  {preset.tags.slice(0, 3).map(tag => (
                    <span key={tag} className="text-xs bg-zinc-700/30 text-zinc-500 px-1.5 py-0.5 rounded">
                      {tag}
                    </span>
                  ))}
                </div>
                
                {/* Install Button */}
                {preset.is_installed ? (
                  <Button
                    size="sm"
                    variant="outline"
                    className="w-full border-emerald-500/30 text-emerald-400 hover:bg-emerald-500/10"
                    onClick={() => handleUninstallPreset(preset.id)}
                    disabled={uninstallingPreset === preset.id}
                  >
                    {uninstallingPreset === preset.id ? (
                      <Loader2 className="w-3 h-3 animate-spin mr-1" />
                    ) : (
                      <CheckCircle className="w-3 h-3 mr-1" />
                    )}
                    Installed
                  </Button>
                ) : (
                  <Button
                    size="sm"
                    className="w-full bg-violet-600 hover:bg-violet-500"
                    onClick={() => handleInstallPreset(preset.id)}
                    disabled={installingPreset === preset.id}
                  >
                    {installingPreset === preset.id ? (
                      <Loader2 className="w-3 h-3 animate-spin mr-1" />
                    ) : (
                      <Plus className="w-3 h-3 mr-1" />
                    )}
                    Install
                  </Button>
                )}
              </div>
            );
          })}
        </div>
        
        {presets.length === 0 && (
          <div className="text-center py-12 text-zinc-500">
            <Search className="w-12 h-12 mx-auto mb-3 opacity-50" />
            <p>No presets found</p>
            <p className="text-sm mt-1">Try a different search or category</p>
          </div>
        )}
      </div>

      {/* Add Agent Modal */}
      {showAddModal && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50">
          <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6 w-full max-w-lg mx-4">
            <div className="flex items-center justify-between mb-6">
              <h3 className="text-lg font-semibold text-zinc-100">Add Custom Agent</h3>
              <button onClick={() => setShowAddModal(false)} className="text-zinc-500 hover:text-zinc-300">
                <X className="w-5 h-5" />
              </button>
            </div>
            
            <div className="space-y-4">
              <div>
                <label className="block text-sm text-zinc-400 mb-2">Agent Name</label>
                <input
                  type="text"
                  placeholder="My Custom Agent"
                  value={newAgentName}
                  onChange={(e) => setNewAgentName(e.target.value)}
                  className="w-full px-4 py-2 bg-zinc-800/50 border border-zinc-700/50 rounded-lg text-zinc-200 placeholder-zinc-500 focus:outline-none focus:border-violet-500/50"
                />
              </div>
              
              <div>
                <label className="block text-sm text-zinc-400 mb-2">Endpoint URL</label>
                <div className="flex gap-2">
                  <input
                    type="text"
                    placeholder="https://api.example.com/x402/chat"
                    value={newAgentUrl}
                    onChange={(e) => setNewAgentUrl(e.target.value)}
                    className="flex-1 px-4 py-2 bg-zinc-800/50 border border-zinc-700/50 rounded-lg text-zinc-200 placeholder-zinc-500 focus:outline-none focus:border-violet-500/50"
                  />
                  <Button
                    variant="outline"
                    className="border-zinc-700"
                    onClick={handleDiscoverEndpoint}
                    disabled={discovering || !newAgentUrl}
                  >
                    {discovering ? (
                      <Loader2 className="w-4 h-4 animate-spin" />
                    ) : (
                      <Globe className="w-4 h-4" />
                    )}
                  </Button>
                </div>
              </div>
              
              {/* Discovery Results */}
              {discoveredInfo && (
                <div className={`p-4 rounded-lg border ${
                  discoveredInfo.is_x402 
                    ? 'bg-emerald-500/10 border-emerald-500/30' 
                    : 'bg-zinc-800/50 border-zinc-700/50'
                }`}>
                  {discoveredInfo.is_x402 ? (
                    <div className="space-y-2">
                      <div className="flex items-center gap-2 text-emerald-400">
                        <CheckCircle className="w-4 h-4" />
                        <span className="font-medium">X402 Endpoint Detected</span>
                      </div>
                      {discoveredInfo.price && (
                        <div className="text-sm text-zinc-400">
                          Price: <span className="text-emerald-400">{discoveredInfo.price}</span>
                        </div>
                      )}
                      {discoveredInfo.pay_to_address && (
                        <div className="text-xs text-zinc-500 font-mono truncate">
                          Pay to: {discoveredInfo.pay_to_address}
                        </div>
                      )}
                    </div>
                  ) : (
                    <div className="flex items-center gap-2 text-zinc-400">
                      <XCircle className="w-4 h-4" />
                      <span>{discoveredInfo.error || 'Not an X402 endpoint'}</span>
                    </div>
                  )}
                </div>
              )}
            </div>
            
            <div className="flex gap-3 mt-6">
              <Button
                variant="outline"
                className="flex-1 border-zinc-700"
                onClick={() => setShowAddModal(false)}
              >
                Cancel
              </Button>
              <Button
                className="flex-1 bg-violet-600 hover:bg-violet-500"
                onClick={handleAddAgent}
                disabled={!newAgentUrl || !newAgentName}
              >
                Add Agent
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* Chat Modal */}
      {chatAgent && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50">
          <div className="bg-zinc-900 border border-zinc-800 rounded-xl w-full max-w-2xl mx-4 h-[600px] flex flex-col">
            {/* Chat Header */}
              <div className="flex items-center justify-between p-4 border-b border-zinc-800">
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-lg bg-violet-500/20">
                  <Bot className="w-5 h-5 text-violet-400" />
                </div>
                <div>
                  <h3 className="font-medium text-zinc-100">{chatAgent.name}</h3>
                    <div className="text-xs text-zinc-500 flex items-center gap-2">
                      <span className="text-emerald-400">{chatAgent.price}</span>
                      <span className={`px-1.5 py-0.5 rounded font-mono ${chatAgent.method === 'GET' ? 'bg-blue-500/20 text-blue-400' : 'bg-violet-500/20 text-violet-400'}`}>
                        {chatAgent.method || 'POST'}
                      </span>
                      <span>{chatAgent.method === 'GET' ? 'per request (query optional)' : 'per message'}</span>
                    </div>
                </div>
              </div>
              <button onClick={closeChat} className="text-zinc-500 hover:text-zinc-300">
                <X className="w-5 h-5" />
              </button>
            </div>
            
            {/* Chat / GET Results Panel */}
            <div className="flex-1 overflow-y-auto p-4 space-y-4">
              {!getResults && chatMessages.length === 0 && (
                <div className="text-center text-zinc-500 py-12">
                  <MessageSquare className="w-12 h-12 mx-auto mb-3 opacity-50" />
                  <p>{(chatAgent.method || '').toUpperCase() === 'GET' ? 'Send a request (query optional)' : 'Start a conversation'}</p>
                  <p className="text-xs mt-1">Each request will be charged at {chatAgent.price}</p>
                </div>
              )}

              {/* Render structured GET results if available */}
              {getResults && (chatAgent.method || '').toUpperCase() === 'GET' && (
                <div className="space-y-3">
                  {Array.isArray(getResults) ? (
                    getResults.map((item: any, idx: number) => (
                      <div key={idx} className="p-3 rounded-lg border border-zinc-800 bg-zinc-900/60">
                        <div className="flex items-center justify-between mb-1">
                          <div className="font-semibold text-zinc-100">{item.name || item.id || `Result ${idx + 1}`}</div>
                          {item.score !== undefined && (
                            <span className="text-xs px-1.5 py-0.5 rounded bg-emerald-500/20 text-emerald-300 font-mono">
                              score: {item.score}
                            </span>
                          )}
                        </div>
                        {item.rationale && (
                          <div className="text-sm text-zinc-400 mb-2">{item.rationale}</div>
                        )}
                        {item.summaries && Array.isArray(item.summaries) && item.summaries.length > 0 && (
                          <div className="space-y-1">
                            {item.summaries.slice(0, 4).map((s: any, si: number) => (
                              <div key={si} className="text-xs text-zinc-500">
                                • {s.description || s}
                              </div>
                            ))}
                            {item.summaries.length > 4 && (
                              <div className="text-[11px] text-zinc-600">(+ {item.summaries.length - 4} more)</div>
                            )}
                          </div>
                        )}
                      </div>
                    ))
                  ) : (
                    <pre className="text-xs bg-zinc-900/80 border border-zinc-800 rounded-lg p-3 text-zinc-200 overflow-x-auto">
                      {typeof getResults === 'string' ? getResults : JSON.stringify(getResults, null, 2)}
                    </pre>
                  )}
                </div>
              )}

              {/* Chat transcript for POST or fallback */}
              {(chatAgent.method || '').toUpperCase() !== 'GET' && chatMessages.map((msg, i) => (
                <div key={i} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                  <div className={`max-w-[80%] rounded-lg p-3 ${
                    msg.role === 'user' 
                      ? 'bg-violet-600 text-white' 
                      : 'bg-zinc-800 text-zinc-200'
                  }`}>
                    <p className="text-sm whitespace-pre-wrap">{msg.content}</p>
                    {msg.payment && (
                      <div className="text-xs mt-2 opacity-70 flex items-center gap-1">
                        <DollarSign className="w-3 h-3" />
                        {msg.payment} paid
                      </div>
                    )}
                  </div>
                </div>
              ))}

              {/* If GET and no structured parsing, still show chatMessages (fallback) */}
              {(chatAgent.method || '').toUpperCase() === 'GET' && chatMessages.length > 0 && (
                chatMessages.map((msg, i) => (
                  <div key={`fallback-${i}`} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                    <div className={`max-w-[80%] rounded-lg p-3 ${
                      msg.role === 'user' 
                        ? 'bg-violet-600 text-white' 
                        : 'bg-zinc-800 text-zinc-200'
                    }`}>
                      <p className="text-sm whitespace-pre-wrap">{msg.content}</p>
                      {msg.payment && (
                        <div className="text-xs mt-2 opacity-70 flex items-center gap-1">
                          <DollarSign className="w-3 h-3" />
                          {msg.payment} paid
                        </div>
                      )}
                    </div>
                  </div>
                ))
              )}

              {chatLoading && (
                <div className="flex justify-start">
                  <div className="bg-zinc-800 rounded-lg p-3">
                    <Loader2 className="w-4 h-4 animate-spin text-zinc-400" />
                  </div>
                </div>
              )}

              <div ref={chatEndRef} />
            </div>
            
            {/* Chat / Query Input */}
            <div className="p-4 border-t border-zinc-800">
              <div className="flex gap-2">
                <input
                  type="text"
                  placeholder={chatAgent.method === 'GET' ? 'Enter query (optional for GET)...' : 'Type your message...'}
                  value={chatInput}
                  onChange={(e) => setChatInput(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && handleSendMessage()}
                  className="flex-1 px-4 py-2 bg-zinc-800/50 border border-zinc-700/50 rounded-lg text-zinc-200 placeholder-zinc-500 focus:outline-none focus:border-violet-500/50"
                  disabled={chatLoading}
                />
                <Button
                  className="bg-violet-600 hover:bg-violet-500"
                  onClick={handleSendMessage}
                  disabled={chatLoading || (!chatInput.trim() && chatAgent.method !== 'GET')}
                >
                  <Send className="w-4 h-4" />
                </Button>
              </div>
              {chatAgent.method === 'GET' && (
                <p className="text-xs text-zinc-500 mt-2">
                  GET agents can be called without a query; leave blank to fetch defaults.
                </p>
              )}
              {!walletInfo?.configured && (
                <p className="text-xs text-amber-400 mt-2">
                  Wallet not configured. Configure your wallet in Settings to chat.
                </p>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

