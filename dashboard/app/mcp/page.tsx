'use client';

import { useState, useEffect } from 'react';
import {
  fetchMCPServers,
  createMCPServer,
  deleteMCPServer,
  connectMCPServer,
  disconnectMCPServer,
  refreshMCPServer,
  fetchMCPPresets,
  fetchMCPPresetCategories,
  installMCPPreset,
  uninstallMCPPreset,
  MCPServer,
  MCPPreset,
  MCPPresetCategory,
} from '@/lib/api';
import { Button } from '@/components/ui/button';
import {
  Server,
  Plus,
  Trash2,
  RefreshCw,
  Power,
  PowerOff,
  Wrench,
  FileText,
  MessageSquare,
  Loader2,
  AlertCircle,
  CheckCircle,
  XCircle,
  Globe,
  Terminal,
  ChevronDown,
  ChevronRight,
  X,
  Download,
  Package,
  Search,
  Star,
  ExternalLink,
  Folder,
  Brain,
  Database,
  Calendar,
  Github,
  Clock,
  Cloud,
  Box,
  Sparkles,
  BookOpen,
  BarChart,
  Twitter,
  List,
  CheckSquare,
  HardDrive,
  Lightbulb,
  GitBranch,
  Monitor,
} from 'lucide-react';

// Icon mapping for presets
const iconMap: Record<string, React.ElementType> = {
  folder: Folder,
  globe: Globe,
  brain: Brain,
  database: Database,
  calendar: Calendar,
  github: Github,
  search: Search,
  clock: Clock,
  cloud: Cloud,
  box: Box,
  sparkles: Sparkles,
  'book-open': BookOpen,
  'bar-chart': BarChart,
  twitter: Twitter,
  list: List,
  'check-square': CheckSquare,
  'hard-drive': HardDrive,
  lightbulb: Lightbulb,
  'git-branch': GitBranch,
  monitor: Monitor,
  terminal: Terminal,
  'message-square': MessageSquare,
  'file-text': FileText,
  'alert-triangle': AlertCircle,
  server: Server,
};

type Tab = 'catalog' | 'installed' | 'custom';

export default function MCPPage() {
  const [activeTab, setActiveTab] = useState<Tab>('catalog');
  const [servers, setServers] = useState<MCPServer[]>([]);
  const [presets, setPresets] = useState<MCPPreset[]>([]);
  const [categories, setCategories] = useState<MCPPresetCategory[]>([]);
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expandedServers, setExpandedServers] = useState<Set<string>>(new Set());
  const [actionLoading, setActionLoading] = useState<string | null>(null);
  const [showAddForm, setShowAddForm] = useState(false);
  const [showConfigModal, setShowConfigModal] = useState<MCPPreset | null>(null);
  const [configValues, setConfigValues] = useState<Record<string, string>>({});
  const [newServer, setNewServer] = useState({
    name: '',
    description: '',
    server_type: 'sse' as 'stdio' | 'sse' | 'http' | 'websocket',
    url: '',
    command: '',
    args: '',
    auto_connect: true,
  });

  useEffect(() => {
    loadData();
  }, []);

  useEffect(() => {
    if (activeTab === 'catalog') {
      loadPresets();
    }
  }, [selectedCategory, searchQuery]);

  const loadData = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const [serversData, presetsData, categoriesData] = await Promise.all([
        fetchMCPServers(),
        fetchMCPPresets(),
        fetchMCPPresetCategories(),
      ]);
      
      setServers(serversData.items);
      setPresets(presetsData.items);
      setCategories(categoriesData.categories);
    } catch (err: any) {
      setError(err.message || 'Failed to load data');
    } finally {
      setLoading(false);
    }
  };

  const loadPresets = async () => {
    try {
      const data = await fetchMCPPresets({
        category: selectedCategory || undefined,
        search: searchQuery || undefined,
      });
      setPresets(data.items);
    } catch (err: any) {
      console.error('Failed to load presets:', err);
    }
  };

  const loadServers = async () => {
    try {
      const data = await fetchMCPServers();
      setServers(data.items);
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handleInstallPreset = async (preset: MCPPreset) => {
    if (preset.requires_config && preset.config_fields?.length) {
      setShowConfigModal(preset);
      setConfigValues({});
      return;
    }
    
    try {
      setActionLoading(preset.id);
      const result = await installMCPPreset(preset.id);
      
      if (result.success) {
        await loadData();
      } else if (result.requires_config && result.missing_config) {
        setShowConfigModal(preset);
        setConfigValues({});
      }
    } catch (err: any) {
      setError(err.message);
    } finally {
      setActionLoading(null);
    }
  };

  const handleInstallWithConfig = async () => {
    if (!showConfigModal) return;
    
    try {
      setActionLoading(showConfigModal.id);
      const result = await installMCPPreset(showConfigModal.id, configValues);
      
      if (result.success) {
        setShowConfigModal(null);
        setConfigValues({});
        await loadData();
      } else if (result.requires_config && result.missing_config) {
        setError(`Missing required config: ${result.missing_config.join(', ')}`);
      }
    } catch (err: any) {
      setError(err.message);
    } finally {
      setActionLoading(null);
    }
  };

  const handleUninstallPreset = async (preset: MCPPreset) => {
    if (!confirm(`Uninstall ${preset.name}?`)) return;
    
    try {
      setActionLoading(preset.id);
      await uninstallMCPPreset(preset.id);
      await loadData();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setActionLoading(null);
    }
  };

  const handleConnect = async (server: MCPServer) => {
    try {
      setActionLoading(server.id);
      await connectMCPServer(server.id);
      await loadServers();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setActionLoading(null);
    }
  };

  const handleDisconnect = async (server: MCPServer) => {
    try {
      setActionLoading(server.id);
      await disconnectMCPServer(server.id);
      await loadServers();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setActionLoading(null);
    }
  };

  const handleRefresh = async (server: MCPServer) => {
    try {
      setActionLoading(server.id);
      await refreshMCPServer(server.id);
      await loadServers();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setActionLoading(null);
    }
  };

  const handleDelete = async (server: MCPServer) => {
    if (!confirm(`Delete MCP server "${server.name}"?`)) return;
    try {
      setActionLoading(server.id);
      await deleteMCPServer(server.id);
      await loadServers();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setActionLoading(null);
    }
  };

  const handleAddServer = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      setActionLoading('new');
      
      const data: any = {
        name: newServer.name,
        description: newServer.description || undefined,
        server_type: newServer.server_type,
        auto_connect: newServer.auto_connect,
      };

      if (newServer.server_type === 'stdio') {
        data.command = newServer.command;
        data.args = newServer.args ? newServer.args.split(',').map(a => a.trim()) : undefined;
      } else {
        data.url = newServer.url;
      }

      await createMCPServer(data);
      setShowAddForm(false);
      setNewServer({
        name: '',
        description: '',
        server_type: 'sse',
        url: '',
        command: '',
        args: '',
        auto_connect: true,
      });
      await loadServers();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setActionLoading(null);
    }
  };

  const toggleExpand = (serverId: string) => {
    setExpandedServers(prev => {
      const next = new Set(prev);
      if (next.has(serverId)) {
        next.delete(serverId);
      } else {
        next.add(serverId);
      }
      return next;
    });
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'connected':
        return 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30';
      case 'connecting':
        return 'bg-blue-500/10 text-blue-400 border-blue-500/30';
      case 'error':
        return 'bg-red-500/10 text-red-400 border-red-500/30';
      default:
        return 'bg-zinc-500/10 text-zinc-400 border-zinc-500/30';
    }
  };

  const getCategoryColor = (category: string) => {
    const colors: Record<string, string> = {
      official: 'bg-violet-500/10 text-violet-400 border-violet-500/30',
      productivity: 'bg-blue-500/10 text-blue-400 border-blue-500/30',
      development: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30',
      data: 'bg-amber-500/10 text-amber-400 border-amber-500/30',
      web: 'bg-cyan-500/10 text-cyan-400 border-cyan-500/30',
      ai: 'bg-pink-500/10 text-pink-400 border-pink-500/30',
      communication: 'bg-indigo-500/10 text-indigo-400 border-indigo-500/30',
      utilities: 'bg-zinc-500/10 text-zinc-400 border-zinc-500/30',
    };
    return colors[category] || colors.utilities;
  };

  const getPresetIcon = (iconName: string) => {
    return iconMap[iconName] || Server;
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-zinc-100 flex items-center gap-3">
            <Package className="w-7 h-7 text-violet-400" />
            MCP Servers
          </h1>
          <p className="text-zinc-500 mt-1">
            Extend agent capabilities with MCP server integrations
          </p>
        </div>
        <Button
          onClick={loadData}
          disabled={loading}
          variant="outline"
          className="border-zinc-700 bg-zinc-800/50 hover:bg-zinc-700/50"
        >
          <RefreshCw className={`w-4 h-4 mr-2 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </Button>
      </div>

      {error && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-4 flex items-center justify-between text-red-400">
          <div className="flex items-center gap-3">
            <AlertCircle className="w-5 h-5" />
            {error}
          </div>
          <button onClick={() => setError(null)}>
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Tabs */}
      <div className="flex gap-1 p-1 bg-zinc-800/50 rounded-lg w-fit">
        <button
          onClick={() => setActiveTab('catalog')}
          className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
            activeTab === 'catalog'
              ? 'bg-violet-600 text-white'
              : 'text-zinc-400 hover:text-zinc-200 hover:bg-zinc-700/50'
          }`}
        >
          <Package className="w-4 h-4 inline mr-2" />
          Catalog
        </button>
        <button
          onClick={() => setActiveTab('installed')}
          className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
            activeTab === 'installed'
              ? 'bg-violet-600 text-white'
              : 'text-zinc-400 hover:text-zinc-200 hover:bg-zinc-700/50'
          }`}
        >
          <CheckCircle className="w-4 h-4 inline mr-2" />
          Installed ({servers.length})
        </button>
        <button
          onClick={() => setActiveTab('custom')}
          className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
            activeTab === 'custom'
              ? 'bg-violet-600 text-white'
              : 'text-zinc-400 hover:text-zinc-200 hover:bg-zinc-700/50'
          }`}
        >
          <Plus className="w-4 h-4 inline mr-2" />
          Custom
        </button>
      </div>

      {/* Catalog Tab */}
      {activeTab === 'catalog' && (
        <div className="space-y-6">
          {/* Search and Filter */}
          <div className="flex gap-4">
            <div className="flex-1 relative">
              <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-zinc-500" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search MCP servers..."
                className="w-full bg-zinc-800/50 border border-zinc-700 rounded-lg pl-10 pr-4 py-2 text-zinc-200 focus:outline-none focus:border-violet-500"
              />
            </div>
            <select
              value={selectedCategory || ''}
              onChange={(e) => setSelectedCategory(e.target.value || null)}
              className="bg-zinc-800/50 border border-zinc-700 rounded-lg px-4 py-2 text-zinc-200 focus:outline-none focus:border-violet-500"
            >
              <option value="">All Categories</option>
              {categories.map((cat) => (
                <option key={cat.id} value={cat.id}>
                  {cat.name} ({cat.count})
                </option>
              ))}
            </select>
          </div>

          {/* Category Pills */}
          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => setSelectedCategory(null)}
              className={`px-3 py-1.5 rounded-full text-sm transition-colors ${
                !selectedCategory
                  ? 'bg-violet-600 text-white'
                  : 'bg-zinc-800 text-zinc-400 hover:bg-zinc-700'
              }`}
            >
              All
            </button>
            {categories.map((cat) => (
              <button
                key={cat.id}
                onClick={() => setSelectedCategory(cat.id)}
                className={`px-3 py-1.5 rounded-full text-sm transition-colors ${
                  selectedCategory === cat.id
                    ? 'bg-violet-600 text-white'
                    : 'bg-zinc-800 text-zinc-400 hover:bg-zinc-700'
                }`}
              >
                {cat.name}
              </button>
            ))}
          </div>

          {/* Presets Grid */}
          {loading ? (
            <div className="flex items-center justify-center h-64">
              <Loader2 className="w-6 h-6 animate-spin text-zinc-400" />
            </div>
          ) : presets.length === 0 ? (
            <div className="text-center py-12 text-zinc-500">
              No presets found matching your criteria
            </div>
          ) : (
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {presets.map((preset) => {
                const Icon = getPresetIcon(preset.icon);
                const isLoading = actionLoading === preset.id;
                
                return (
                  <div
                    key={preset.id}
                    className={`bg-zinc-900/50 border rounded-xl p-5 transition-all hover:border-zinc-600 ${
                      preset.is_installed ? 'border-emerald-500/30' : 'border-zinc-800'
                    }`}
                  >
                    <div className="flex items-start gap-4">
                      <div className={`p-2.5 rounded-lg ${
                        preset.is_installed ? 'bg-emerald-500/10' : 'bg-violet-500/10'
                      }`}>
                        <Icon className={`w-5 h-5 ${
                          preset.is_installed ? 'text-emerald-400' : 'text-violet-400'
                        }`} />
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2">
                          <h3 className="font-semibold text-zinc-100 truncate">{preset.name}</h3>
                          {preset.is_installed && (
                            <CheckCircle className="w-4 h-4 text-emerald-400 flex-shrink-0" />
                          )}
                        </div>
                        <p className="text-sm text-zinc-500 mt-1 line-clamp-2">
                          {preset.description}
                        </p>
                      </div>
                    </div>

                    <div className="mt-4 flex flex-wrap gap-2">
                      <span className={`text-xs px-2 py-0.5 rounded border ${getCategoryColor(preset.category)}`}>
                        {preset.category}
                      </span>
                      {preset.tags.slice(0, 2).map((tag) => (
                        <span key={tag} className="text-xs px-2 py-0.5 rounded bg-zinc-800 text-zinc-500">
                          {tag}
                        </span>
                      ))}
                    </div>

                    <div className="mt-4 flex items-center justify-between">
                      <div className="flex items-center gap-2 text-xs text-zinc-500">
                        <Star className="w-3 h-3" />
                        <span>{preset.popularity}% popular</span>
                        {preset.requires_config && (
                          <span className="text-amber-400">• Requires config</span>
                        )}
                      </div>
                      
                      <div className="flex items-center gap-2">
                        {preset.homepage && (
                          <a
                            href={preset.homepage}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="p-1.5 rounded hover:bg-zinc-700/50 text-zinc-500 hover:text-zinc-300"
                          >
                            <ExternalLink className="w-4 h-4" />
                          </a>
                        )}
                        
                        {preset.is_installed ? (
                          <Button
                            onClick={() => handleUninstallPreset(preset)}
                            disabled={isLoading}
                            size="sm"
                            variant="outline"
                            className="border-red-500/30 bg-red-500/10 hover:bg-red-500/20 text-red-400"
                          >
                            {isLoading ? (
                              <Loader2 className="w-4 h-4 animate-spin" />
                            ) : (
                              <>
                                <Trash2 className="w-3 h-3 mr-1" />
                                Uninstall
                              </>
                            )}
                          </Button>
                        ) : (
                          <Button
                            onClick={() => handleInstallPreset(preset)}
                            disabled={isLoading}
                            size="sm"
                            className="bg-violet-600 hover:bg-violet-500"
                          >
                            {isLoading ? (
                              <Loader2 className="w-4 h-4 animate-spin" />
                            ) : (
                              <>
                                <Download className="w-3 h-3 mr-1" />
                                Install
                              </>
                            )}
                          </Button>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* Installed Tab */}
      {activeTab === 'installed' && (
        <div className="space-y-4">
          {servers.length === 0 ? (
            <div className="bg-zinc-900/50 border border-zinc-800 rounded-xl p-12 text-center">
              <Server className="w-12 h-12 text-zinc-600 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-zinc-300 mb-2">No MCP Servers Installed</h3>
              <p className="text-zinc-500 mb-6">
                Browse the catalog to install MCP servers, or add a custom one.
              </p>
              <Button
                onClick={() => setActiveTab('catalog')}
                className="bg-violet-600 hover:bg-violet-500"
              >
                <Package className="w-4 h-4 mr-2" />
                Browse Catalog
              </Button>
            </div>
          ) : (
            servers.map((server) => {
              const isExpanded = expandedServers.has(server.id);
              const isLoading = actionLoading === server.id;

              return (
                <div
                  key={server.id}
                  className="bg-zinc-900/50 border border-zinc-800 rounded-xl overflow-hidden"
                >
                  <div className="p-4">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-4">
                        <button
                          onClick={() => toggleExpand(server.id)}
                          className="text-zinc-500 hover:text-zinc-300"
                        >
                          {isExpanded ? <ChevronDown className="w-5 h-5" /> : <ChevronRight className="w-5 h-5" />}
                        </button>
                        
                        <div className="flex items-center gap-3">
                          <div className="p-2 rounded-lg bg-violet-500/10">
                            {server.server_type === 'stdio' ? (
                              <Terminal className="w-5 h-5 text-violet-400" />
                            ) : (
                              <Globe className="w-5 h-5 text-violet-400" />
                            )}
                          </div>
                          <div>
                            <div className="flex items-center gap-3">
                              <h3 className="font-semibold text-zinc-100">{server.name}</h3>
                              <span className={`text-xs px-2 py-0.5 rounded border ${getStatusColor(server.status)}`}>
                                {server.status}
                              </span>
                            </div>
                            <p className="text-sm text-zinc-500">
                              {server.server_type === 'stdio' 
                                ? `${server.command} ${(server.args || []).join(' ')}`
                                : server.url
                              }
                            </p>
                          </div>
                        </div>
                      </div>

                      <div className="flex items-center gap-2">
                        <div className="flex items-center gap-4 mr-4 text-sm text-zinc-500">
                          <span className="flex items-center gap-1">
                            <Wrench className="w-4 h-4" />
                            {(server.available_tools || []).length}
                          </span>
                        </div>

                        {server.status === 'connected' ? (
                          <>
                            <Button
                              onClick={() => handleRefresh(server)}
                              disabled={isLoading}
                              size="sm"
                              variant="outline"
                              className="border-zinc-700 bg-zinc-800/50 hover:bg-zinc-700/50"
                            >
                              <RefreshCw className={`w-4 h-4 ${isLoading ? 'animate-spin' : ''}`} />
                            </Button>
                            <Button
                              onClick={() => handleDisconnect(server)}
                              disabled={isLoading}
                              size="sm"
                              variant="outline"
                              className="border-red-700/50 bg-red-500/10 hover:bg-red-500/20 text-red-400"
                            >
                              <PowerOff className="w-4 h-4" />
                            </Button>
                          </>
                        ) : (
                          <Button
                            onClick={() => handleConnect(server)}
                            disabled={isLoading}
                            size="sm"
                            className="bg-emerald-600 hover:bg-emerald-500"
                          >
                            {isLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Power className="w-4 h-4 mr-1" />}
                            Connect
                          </Button>
                        )}
                        
                        <Button
                          onClick={() => handleDelete(server)}
                          disabled={isLoading}
                          size="sm"
                          variant="outline"
                          className="border-zinc-700 bg-zinc-800/50 hover:bg-red-500/20 text-zinc-400 hover:text-red-400"
                        >
                          <Trash2 className="w-4 h-4" />
                        </Button>
                      </div>
                    </div>

                    {server.last_error && (
                      <div className="mt-3 text-sm text-red-400 bg-red-500/10 rounded-lg p-2 flex items-center gap-2">
                        <AlertCircle className="w-4 h-4 flex-shrink-0" />
                        {server.last_error}
                      </div>
                    )}
                  </div>

                  {isExpanded && (
                    <div className="border-t border-zinc-800 p-4 bg-zinc-900/30">
                      <h4 className="text-sm font-medium text-zinc-300 mb-3 flex items-center gap-2">
                        <Wrench className="w-4 h-4 text-violet-400" />
                        Tools ({(server.available_tools || []).length})
                      </h4>
                      {(server.available_tools || []).length === 0 ? (
                        <p className="text-xs text-zinc-500">No tools available. Connect to discover tools.</p>
                      ) : (
                        <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
                          {(server.available_tools || []).map((tool: any, i: number) => (
                            <div key={i} className="bg-zinc-800/50 rounded-lg p-2">
                              <div className="font-mono text-sm text-zinc-200">{tool.name}</div>
                              {tool.description && (
                                <div className="text-xs text-zinc-500 mt-1 line-clamp-1">{tool.description}</div>
                              )}
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })
          )}
        </div>
      )}

      {/* Custom Tab */}
      {activeTab === 'custom' && (
        <div className="space-y-6">
          <div className="bg-zinc-900/50 border border-zinc-800 rounded-xl p-6">
            <h2 className="text-lg font-semibold text-zinc-100 mb-4">Add Custom MCP Server</h2>
            
            <form onSubmit={handleAddServer} className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-zinc-400 mb-1">Name *</label>
                  <input
                    type="text"
                    value={newServer.name}
                    onChange={(e) => setNewServer({ ...newServer, name: e.target.value })}
                    className="w-full bg-zinc-800/50 border border-zinc-700 rounded-lg px-3 py-2 text-zinc-200 focus:outline-none focus:border-violet-500"
                    placeholder="my-mcp-server"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-zinc-400 mb-1">Type</label>
                  <select
                    value={newServer.server_type}
                    onChange={(e) => setNewServer({ ...newServer, server_type: e.target.value as any })}
                    className="w-full bg-zinc-800/50 border border-zinc-700 rounded-lg px-3 py-2 text-zinc-200 focus:outline-none focus:border-violet-500"
                  >
                    <option value="sse">SSE (HTTP Server-Sent Events)</option>
                    <option value="http">HTTP (Streamable HTTP)</option>
                    <option value="stdio">STDIO (Local Process)</option>
                    <option value="websocket">WebSocket</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-zinc-400 mb-1">Description</label>
                <input
                  type="text"
                  value={newServer.description}
                  onChange={(e) => setNewServer({ ...newServer, description: e.target.value })}
                  className="w-full bg-zinc-800/50 border border-zinc-700 rounded-lg px-3 py-2 text-zinc-200 focus:outline-none focus:border-violet-500"
                  placeholder="Optional description"
                />
              </div>

              {newServer.server_type === 'stdio' ? (
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-zinc-400 mb-1">Command *</label>
                    <input
                      type="text"
                      value={newServer.command}
                      onChange={(e) => setNewServer({ ...newServer, command: e.target.value })}
                      className="w-full bg-zinc-800/50 border border-zinc-700 rounded-lg px-3 py-2 text-zinc-200 font-mono text-sm focus:outline-none focus:border-violet-500"
                      placeholder="npx"
                      required={newServer.server_type === 'stdio'}
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-zinc-400 mb-1">Arguments</label>
                    <input
                      type="text"
                      value={newServer.args}
                      onChange={(e) => setNewServer({ ...newServer, args: e.target.value })}
                      className="w-full bg-zinc-800/50 border border-zinc-700 rounded-lg px-3 py-2 text-zinc-200 font-mono text-sm focus:outline-none focus:border-violet-500"
                      placeholder="-y, @modelcontextprotocol/server-fetch"
                    />
                    <p className="text-xs text-zinc-500 mt-1">Comma-separated arguments</p>
                  </div>
                </div>
              ) : (
                <div>
                  <label className="block text-sm font-medium text-zinc-400 mb-1">URL *</label>
                  <input
                    type="url"
                    value={newServer.url}
                    onChange={(e) => setNewServer({ ...newServer, url: e.target.value })}
                    className="w-full bg-zinc-800/50 border border-zinc-700 rounded-lg px-3 py-2 text-zinc-200 font-mono text-sm focus:outline-none focus:border-violet-500"
                    placeholder="http://localhost:8001/sse"
                    required={newServer.server_type !== 'stdio'}
                  />
                </div>
              )}

              <div className="flex items-center gap-2">
                <input
                  type="checkbox"
                  id="auto_connect"
                  checked={newServer.auto_connect}
                  onChange={(e) => setNewServer({ ...newServer, auto_connect: e.target.checked })}
                  className="rounded border-zinc-700 bg-zinc-800/50 text-violet-500 focus:ring-violet-500"
                />
                <label htmlFor="auto_connect" className="text-sm text-zinc-400">
                  Auto-connect on server startup
                </label>
              </div>

              <div className="flex justify-end">
                <Button
                  type="submit"
                  disabled={actionLoading === 'new'}
                  className="bg-violet-600 hover:bg-violet-500"
                >
                  {actionLoading === 'new' ? (
                    <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                  ) : (
                    <Plus className="w-4 h-4 mr-2" />
                  )}
                  Add Server
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Config Modal */}
      {showConfigModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6 max-w-md w-full mx-4">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-zinc-100">
                Configure {showConfigModal.name}
              </h2>
              <button onClick={() => setShowConfigModal(null)} className="text-zinc-500 hover:text-zinc-300">
                <X className="w-5 h-5" />
              </button>
            </div>
            
            <p className="text-sm text-zinc-500 mb-4">
              This server requires configuration before it can be installed.
            </p>

            <div className="space-y-4">
              {showConfigModal.config_fields?.map((field) => (
                <div key={field.name}>
                  <label className="block text-sm font-medium text-zinc-400 mb-1">
                    {field.name}
                    {field.required && <span className="text-red-400 ml-1">*</span>}
                  </label>
                  <input
                    type={field.type === 'env' ? 'password' : 'text'}
                    value={configValues[field.name] || ''}
                    onChange={(e) => setConfigValues({ ...configValues, [field.name]: e.target.value })}
                    className="w-full bg-zinc-800/50 border border-zinc-700 rounded-lg px-3 py-2 text-zinc-200 font-mono text-sm focus:outline-none focus:border-violet-500"
                    placeholder={field.default || field.description}
                  />
                  <p className="text-xs text-zinc-500 mt-1">{field.description}</p>
                </div>
              ))}
            </div>

            <div className="flex justify-end gap-3 mt-6">
              <Button
                onClick={() => setShowConfigModal(null)}
                variant="outline"
                className="border-zinc-700 bg-zinc-800/50 hover:bg-zinc-700/50"
              >
                Cancel
              </Button>
              <Button
                onClick={handleInstallWithConfig}
                disabled={actionLoading === showConfigModal.id}
                className="bg-violet-600 hover:bg-violet-500"
              >
                {actionLoading === showConfigModal.id ? (
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                ) : (
                  <Download className="w-4 h-4 mr-2" />
                )}
                Install
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
