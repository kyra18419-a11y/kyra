'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { Plus, Bot, Moon, Sun, Trash2 } from 'lucide-react';
import { Agent, Network, ModelInfo, fetchAgents, fetchNetworks, createAgent, deleteAgent, sleepAgent, wakeAgent, fetchAvailableModels, deployAgentOnchain, fetchDeployStatus, AgentDeployStatus } from '@/lib/api';
import { StatusBadge } from '@/components/status-badge';
import { formatDate } from '@/lib/utils';

const ROLES = ['assistant', 'researcher', 'coder', 'analyst', 'writer', 'frontend', 'custom'];
const CHAINS = [
  { id: 'eth-sepolia', label: 'ETH Sepolia' },
  { id: 'base-sepolia', label: 'Base Sepolia' },
];

export default function AgentsPage() {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [networks, setNetworks] = useState<Network[]>([]);
  const [availableModels, setAvailableModels] = useState<ModelInfo[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [deployingId, setDeployingId] = useState<string | null>(null);
  const [chainSelection, setChainSelection] = useState<Record<string, string>>({});
  const [deployState, setDeployState] = useState<Record<string, { txHash: string; chain: string; status: AgentDeployStatus['status']; onchainId?: number; tokenUri?: string }>>({});
  // All available tools
  const ALL_TOOLS = [
    'read_file', 'read_file_lines', 'write_file', 'search_replace',
    'insert_at_line', 'delete_lines', 'get_file_info', 'list_directory', 'delete_file',
    'create_directory', 'delete_directory', 'move_file', 'copy_file', 'file_exists'
  ];

  const [form, setForm] = useState({
    name: '',
    description: '',
    network_id: '',
    role: 'coder',
    model: '',
    enabled_tools: ALL_TOOLS,
  });

  useEffect(() => {
    loadData();
  }, []);

  async function loadData() {
    try {
      const [agentsData, networksData, modelsData] = await Promise.all([
        fetchAgents(),
        fetchNetworks(),
        fetchAvailableModels(),
      ]);
      setAgents(agentsData.items);
      setNetworks(networksData.items);
      setAvailableModels(modelsData.models);
      
      // Set defaults
      if (networksData.items.length > 0 && !form.network_id) {
        setForm(f => ({ ...f, network_id: networksData.items[0].id }));
      }
      if (modelsData.models.length > 0 && !form.model) {
        setForm(f => ({ ...f, model: modelsData.models[0].id }));
      }
    } catch (error) {
      console.error('Failed to load data:', error);
    } finally {
      setLoading(false);
    }
  }

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    try {
      await createAgent(form);
      setForm({ 
        name: '', 
        description: '', 
        network_id: networks[0]?.id || '', 
        role: 'assistant', 
        model: availableModels[0]?.id || '', 
        enabled_tools: ALL_TOOLS 
      });
      setShowCreate(false);
      loadData();
    } catch (error) {
      console.error('Failed to create agent:', error);
    }
  }

  async function handleDelete(id: string) {
    if (!confirm('Are you sure you want to delete this agent?')) return;
    try {
      await deleteAgent(id);
      loadData();
    } catch (error) {
      console.error('Failed to delete agent:', error);
    }
  }

  async function toggleStatus(agent: Agent) {
    try {
      if (agent.status === 'offline') {
        await wakeAgent(agent.id);
      } else {
        await sleepAgent(agent.id);
      }
      loadData();
    } catch (error) {
      console.error('Failed to toggle agent status:', error);
    }
  }

  const chainForAgent = (agentId: string) => chainSelection[agentId] || CHAINS[0].id;

  async function handleDeploy(agentId: string) {
    const chain = chainForAgent(agentId);
    try {
      setDeployingId(agentId);
      const result = await deployAgentOnchain(agentId, chain);
      setDeployState((prev) => ({
        ...prev,
        [agentId]: {
          txHash: '0x' + result.tx_hash,
          chain,
          status: result.onchain_agent_id ? 'success' : 'pending',
          onchainId: result.onchain_agent_id ?? undefined,
          tokenUri: result.token_uri,
        },
      }));
      const onchainId = result.onchain_agent_id ?? 'pending';
      window.alert(`Deployed on ${chain}\nOn-chain ID: ${onchainId}\nTx: 0x${result.tx_hash}`);
    } catch (error) {
      console.error('Failed to deploy agent:', error);
      window.alert('Failed to deploy agent. Check server logs or console for details.');
    } finally {
      setDeployingId(null);
    }
  }

  useEffect(() => {
    const interval = setInterval(async () => {
      for (const [agentId, info] of Object.entries(deployState)) {
        if (info.status === 'pending') {
          try {
            const status = await fetchDeployStatus(agentId, info.txHash, info.chain);
            if (status.status !== 'pending') {
              setDeployState((prev) => ({
                ...prev,
                [agentId]: {
                  ...info,
                  status: status.status,
                  onchainId: status.agent_id_onchain ?? info.onchainId,
                },
              }));
            }
          } catch (err) {
            console.error('Failed to poll deploy status', err);
          }
        }
      }
    }, 8000);
    return () => clearInterval(interval);
  }, [deployState]);

  const explorerUrl = (chain: string, txHash: string) => {
    if (chain === 'eth-sepolia') return `https://sepolia.etherscan.io/tx/0x${txHash}`;
    if (chain === 'base-sepolia') return `https://sepolia.basescan.org/tx/0x${txHash}`;
    return '';
  };

  return (
    <div className="space-y-6 animate-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Agents</h1>
          <p className="text-muted-foreground">Manage your AI agents</p>
        </div>
        <button
          onClick={() => setShowCreate(true)}
          className="flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
          disabled={networks.length === 0}
        >
          <Plus className="h-4 w-4" />
          New Agent
        </button>
      </div>

      {/* Create Modal */}
      {showCreate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-background/80 backdrop-blur-sm">
          <div className="w-full max-w-md rounded-xl border bg-card p-6 shadow-lg">
            <h2 className="text-xl font-semibold mb-4">Create Agent</h2>
            <form onSubmit={handleCreate} className="space-y-4">
              <div>
                <label className="text-sm font-medium">Name</label>
                <input
                  type="text"
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  className="mt-1 w-full rounded-lg border bg-background px-3 py-2 text-sm"
                  placeholder="Research Assistant"
                  required
                />
              </div>
              <div>
                <label className="text-sm font-medium">Network</label>
                <select
                  value={form.network_id}
                  onChange={(e) => setForm({ ...form, network_id: e.target.value })}
                  className="mt-1 w-full rounded-lg border bg-background px-3 py-2 text-sm"
                  required
                >
                  {networks.map((o) => (
                    <option key={o.id} value={o.id}>{o.name}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="text-sm font-medium">Role</label>
                <select
                  value={form.role}
                  onChange={(e) => setForm({ ...form, role: e.target.value })}
                  className="mt-1 w-full rounded-lg border bg-background px-3 py-2 text-sm"
                >
                  {ROLES.map((r) => (
                    <option key={r} value={r}>{r}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="text-sm font-medium">Model</label>
                <select
                  value={form.model}
                  onChange={(e) => setForm({ ...form, model: e.target.value })}
                  className="mt-1 w-full rounded-lg border bg-background px-3 py-2 text-sm"
                >
                  {availableModels.length === 0 ? (
                    <option value="">No models available - configure API keys in Settings</option>
                  ) : (
                    availableModels.map((m) => (
                      <option key={m.id} value={m.id}>
                        {m.name} ({m.provider})
                      </option>
                    ))
                  )}
                </select>
                {availableModels.length === 0 && (
                  <p className="mt-1 text-xs text-amber-500">
                    <Link href="/settings" className="underline">Go to Settings</Link> to configure API keys
                  </p>
                )}
              </div>
              <div>
                <label className="text-sm font-medium">Description</label>
                <textarea
                  value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                  className="mt-1 w-full rounded-lg border bg-background px-3 py-2 text-sm"
                  placeholder="Optional description..."
                  rows={2}
                />
              </div>
              <div className="flex gap-2 justify-end">
                <button
                  type="button"
                  onClick={() => setShowCreate(false)}
                  className="rounded-lg border px-4 py-2 text-sm hover:bg-muted"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="rounded-lg bg-primary px-4 py-2 text-sm text-primary-foreground hover:bg-primary/90"
                >
                  Create
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Agents Grid */}
      {loading ? (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-48 animate-pulse rounded-xl border bg-muted" />
          ))}
        </div>
      ) : networks.length === 0 ? (
        <div className="flex flex-col items-center justify-center rounded-xl border border-dashed p-12">
          <Bot className="h-12 w-12 text-muted-foreground mb-4" />
          <p className="text-muted-foreground">Create an network first</p>
          <Link href="/networks" className="mt-4 text-primary hover:underline">
            Go to Networks
          </Link>
        </div>
      ) : agents.length === 0 ? (
        <div className="flex flex-col items-center justify-center rounded-xl border border-dashed p-12">
          <Bot className="h-12 w-12 text-muted-foreground mb-4" />
          <p className="text-muted-foreground">No agents yet</p>
          <button
            onClick={() => setShowCreate(true)}
            className="mt-4 text-primary hover:underline"
          >
            Create your first agent
          </button>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {agents.map((agent) => (
            <div
              key={agent.id}
              className="group rounded-xl border bg-card p-6 transition-all hover:border-primary/50 hover:shadow-lg"
            >
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-3">
                  <div className="rounded-lg bg-purple-500/10 p-2.5">
                    <Bot className="h-5 w-5 text-purple-500" />
                  </div>
                  <div>
                    <h3 className="font-semibold">{agent.name}</h3>
                    <p className="text-sm text-muted-foreground capitalize">
                      {agent.role}
                    </p>
                  </div>
                </div>
                <StatusBadge status={agent.status} />
              </div>

              <div className="mt-4 space-y-2">
                <div className="flex items-center justify-between text-sm">
                  <span className="text-muted-foreground">Model</span>
                  <span className="font-mono text-xs">{agent.model}</span>
                </div>
                <div className="flex items-center justify-between text-sm">
                  <span className="text-muted-foreground">Created</span>
                  <span>{formatDate(agent.created_at)}</span>
                </div>
              </div>

              <div className="mt-4 space-y-2 rounded-lg border bg-muted/30 p-3">
                {agent.erc8004_chain && agent.erc8004_tx_hash ? (
                  <div className="text-xs space-y-2">
                    <div className="flex items-center gap-2 text-green-600 dark:text-green-400">
                      <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                      </svg>
                      <span className="font-medium">Deployed on-chain</span>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-muted-foreground">Chain</span>
                      <span className="font-medium capitalize">{agent.erc8004_chain.replace('-', ' ')}</span>
                    </div>
                    {agent.erc8004_onchain_id && (
                      <div className="flex items-center justify-between">
                        <span className="text-muted-foreground">On-chain ID</span>
                        <span className="font-mono">{agent.erc8004_onchain_id}</span>
                      </div>
                    )}
                    <div className="flex items-center justify-between">
                      <span className="text-muted-foreground">Tx</span>
                      <a
                        className="text-primary underline"
                        href={explorerUrl(agent.erc8004_chain, agent.erc8004_tx_hash) || '#'}
                        target="_blank"
                        rel="noreferrer"
                      >
                        0x{agent.erc8004_tx_hash.slice(0, 10)}...
                      </a>
                    </div>
                    {agent.erc8004_token_uri && (
                      <div className="flex items-center justify-between">
                        <span className="text-muted-foreground">Metadata</span>
                        <a
                          className="text-primary underline"
                          href={agent.erc8004_token_uri}
                          target="_blank"
                          rel="noreferrer"
                        >
                          View
                        </a>
                      </div>
                    )}
                  </div>
                ) : (
                  <>
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-muted-foreground">Deploy chain</span>
                      <select
                        value={chainForAgent(agent.id)}
                        onChange={(e) =>
                          setChainSelection((prev) => ({ ...prev, [agent.id]: e.target.value }))
                        }
                        className="rounded-md border bg-background px-2 py-1 text-xs"
                      >
                        {CHAINS.map((chain) => (
                          <option key={chain.id} value={chain.id}>{chain.label}</option>
                        ))}
                      </select>
                    </div>
                    <button
                      onClick={() => handleDeploy(agent.id)}
                      disabled={deployingId === agent.id}
                      className="w-full rounded-lg bg-primary px-3 py-2 text-sm text-primary-foreground hover:bg-primary/90 disabled:cursor-not-allowed disabled:opacity-60"
                    >
                      {deployingId === agent.id ? 'Deploying...' : 'Deploy on-chain'}
                    </button>
                    {deployState[agent.id] && (
                      <div className="text-xs space-y-1">
                        <div className="flex items-center justify-between">
                          <span className="text-muted-foreground">Status</span>
                          <span className="font-medium capitalize">{deployState[agent.id].status}</span>
                        </div>
                        <div className="flex items-center justify-between">
                          <span className="text-muted-foreground">Tx</span>
                          <a
                            className="text-primary underline"
                            href={explorerUrl(deployState[agent.id].chain, deployState[agent.id].txHash) || '#'}
                            target="_blank"
                            rel="noreferrer"
                          >
                            {deployState[agent.id].txHash.slice(0, 10)}...
                          </a>
                        </div>
                        {deployState[agent.id].onchainId && (
                          <div className="flex items-center justify-between">
                            <span className="text-muted-foreground">On-chain ID</span>
                            <span className="font-mono">{deployState[agent.id].onchainId}</span>
                          </div>
                        )}
                      </div>
                    )}
                  </>
                )}
              </div>

              <div className="mt-4 flex gap-2">
                <button
                  onClick={() => toggleStatus(agent)}
                  className="flex-1 flex items-center justify-center gap-2 rounded-lg border px-3 py-2 text-sm hover:bg-muted"
                >
                  {agent.status === 'offline' ? (
                    <>
                      <Sun className="h-4 w-4" /> Wake
                    </>
                  ) : (
                    <>
                      <Moon className="h-4 w-4" /> Sleep
                    </>
                  )}
                </button>
                <button
                  onClick={() => handleDelete(agent.id)}
                  className="rounded-lg border px-3 py-2 text-sm hover:bg-destructive/10 hover:border-destructive/50"
                >
                  <Trash2 className="h-4 w-4 text-destructive" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}


