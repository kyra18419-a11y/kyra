'use client';

import { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import Link from 'next/link';
import { ArrowLeft, Bot, Plus, Trash2 } from 'lucide-react';
import { Network, Agent, ModelInfo, fetchNetwork, fetchAgents, createAgent, deleteAgent, fetchAvailableModels } from '@/lib/api';
import { StatusBadge } from '@/components/status-badge';
import { formatDate } from '@/lib/utils';

const ROLES = ['assistant', 'researcher', 'coder', 'analyst', 'writer', 'frontend', 'custom'];

export default function NetworkDetailPage() {
  const params = useParams();
  const [network, setNetwork] = useState<Network | null>(null);
  const [agents, setAgents] = useState<Agent[]>([]);
  const [availableModels, setAvailableModels] = useState<ModelInfo[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  // All available tools
  const ALL_TOOLS = [
    'read_file', 'read_file_lines', 'write_file', 'search_replace',
    'insert_at_line', 'delete_lines', 'get_file_info', 'list_directory', 'delete_file',
    'create_directory', 'delete_directory', 'move_file', 'copy_file', 'file_exists'
  ];

  const [form, setForm] = useState({
    name: '',
    role: 'assistant',
    model: '',
    enabled_tools: ALL_TOOLS,
  });

  useEffect(() => {
    loadData();
  }, [params.id]);

  async function loadData() {
    try {
      const [networkData, agentsData, modelsData] = await Promise.all([
        fetchNetwork(params.id as string),
        fetchAgents(params.id as string),
        fetchAvailableModels(),
      ]);
      setNetwork(networkData);
      setAgents(agentsData.items);
      setAvailableModels(modelsData.models);
      
      // Set default model if not set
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
    if (!network) return;
    try {
      await createAgent({ ...form, network_id: network.id });
      setForm({ name: '', role: 'assistant', model: availableModels[0]?.id || '', enabled_tools: ALL_TOOLS });
      setShowCreate(false);
      loadData();
    } catch (error) {
      console.error('Failed to create agent:', error);
    }
  }

  async function handleDelete(id: string) {
    if (!confirm('Delete this agent?')) return;
    try {
      await deleteAgent(id);
      loadData();
    } catch (error) {
      console.error('Failed to delete agent:', error);
    }
  }

  if (loading) {
    return (
      <div className="space-y-6 animate-in">
        <div className="h-8 w-48 animate-pulse rounded bg-muted" />
        <div className="h-64 animate-pulse rounded-xl border bg-muted" />
      </div>
    );
  }

  if (!network) {
    return (
      <div className="flex flex-col items-center justify-center p-12">
        <p className="text-muted-foreground">Network not found</p>
        <Link href="/networks" className="mt-4 text-primary hover:underline">
          Back to Networks
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-in">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Link href="/networks" className="rounded-lg border p-2 hover:bg-muted">
          <ArrowLeft className="h-4 w-4" />
        </Link>
        <div className="flex-1">
          <h1 className="text-2xl font-bold">{network.name}</h1>
          {network.description && (
            <p className="text-muted-foreground">{network.description}</p>
          )}
        </div>
        <button
          onClick={() => setShowCreate(true)}
          className="flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm text-primary-foreground hover:bg-primary/90"
        >
          <Plus className="h-4 w-4" />
          Add Agent
        </button>
      </div>

      {/* Create Modal */}
      {showCreate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-background/80 backdrop-blur-sm">
          <div className="w-full max-w-md rounded-xl border bg-card p-6 shadow-lg">
            <h2 className="text-xl font-semibold mb-4">Add Agent to {network.name}</h2>
            <form onSubmit={handleCreate} className="space-y-4">
              <div>
                <label className="text-sm font-medium">Name</label>
                <input
                  type="text"
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  className="mt-1 w-full rounded-lg border bg-background px-3 py-2 text-sm"
                  required
                />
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

      {/* Stats */}
      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-xl border bg-card p-4">
          <p className="text-sm text-muted-foreground">Agents</p>
          <p className="text-2xl font-bold">{network.agent_count}</p>
        </div>
        <div className="rounded-xl border bg-card p-4">
          <p className="text-sm text-muted-foreground">Tasks</p>
          <p className="text-2xl font-bold">{network.task_count}</p>
        </div>
      </div>

      {/* Agents */}
      <div>
        <h2 className="text-lg font-semibold mb-4">Agents</h2>
        {agents.length === 0 ? (
          <div className="flex flex-col items-center justify-center rounded-xl border border-dashed p-12">
            <Bot className="h-12 w-12 text-muted-foreground mb-4" />
            <p className="text-muted-foreground">No agents in this network</p>
            <button
              onClick={() => setShowCreate(true)}
              className="mt-4 text-primary hover:underline"
            >
              Add your first agent
            </button>
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {agents.map((agent) => (
              <div
                key={agent.id}
                className="rounded-xl border bg-card p-4 transition-all hover:border-primary/50"
              >
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-3">
                    <div className="rounded-lg bg-purple-500/10 p-2">
                      <Bot className="h-4 w-4 text-purple-500" />
                    </div>
                    <div>
                      <h3 className="font-medium">{agent.name}</h3>
                      <p className="text-xs text-muted-foreground capitalize">{agent.role}</p>
                    </div>
                  </div>
                  <StatusBadge status={agent.status} />
                </div>
                <div className="mt-3 text-xs text-muted-foreground">
                  Model: {agent.model.split('/').pop()}
                </div>
                <div className="mt-2 flex justify-end">
                  <button
                    onClick={() => handleDelete(agent.id)}
                    className="rounded p-1 hover:bg-destructive/10"
                  >
                    <Trash2 className="h-4 w-4 text-destructive" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}


