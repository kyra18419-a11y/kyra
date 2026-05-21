'use client';

import { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import Link from 'next/link';
import { ArrowLeft, Bot, ListTodo, Moon, Sun, Save } from 'lucide-react';
import { Agent, Task, ModelInfo, fetchAgent, fetchTasks, updateAgent, sleepAgent, wakeAgent, fetchAvailableModels } from '@/lib/api';
import { StatusBadge } from '@/components/status-badge';
import { formatDate } from '@/lib/utils';

export default function AgentDetailPage() {
  const params = useParams();
  const [agent, setAgent] = useState<Agent | null>(null);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [availableModels, setAvailableModels] = useState<ModelInfo[]>([]);
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState(false);
  const [editForm, setEditForm] = useState({ name: '', model: '', description: '' });

  useEffect(() => {
    loadData();
  }, [params.id]);

  async function loadData() {
    try {
      const [agentData, modelsData] = await Promise.all([
        fetchAgent(params.id as string),
        fetchAvailableModels(),
      ]);
      setAgent(agentData);
      setAvailableModels(modelsData.models);
      setEditForm({
        name: agentData.name,
        model: agentData.model,
        description: agentData.description || '',
      });

      const tasksData = await fetchTasks({ agentId: params.id as string });
      setTasks(tasksData.items);
    } catch (error) {
      console.error('Failed to load data:', error);
    } finally {
      setLoading(false);
    }
  }

  async function handleSave() {
    if (!agent) return;
    try {
      await updateAgent(agent.id, editForm);
      setEditing(false);
      loadData();
    } catch (error) {
      console.error('Failed to update agent:', error);
    }
  }

  async function toggleStatus() {
    if (!agent) return;
    try {
      if (agent.status === 'offline') {
        await wakeAgent(agent.id);
      } else {
        await sleepAgent(agent.id);
      }
      loadData();
    } catch (error) {
      console.error('Failed to toggle status:', error);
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

  if (!agent) {
    return (
      <div className="flex flex-col items-center justify-center p-12">
        <p className="text-muted-foreground">Agent not found</p>
        <Link href="/agents" className="mt-4 text-primary hover:underline">
          Back to Agents
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-in">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Link href="/agents" className="rounded-lg border p-2 hover:bg-muted">
          <ArrowLeft className="h-4 w-4" />
        </Link>
        <div className="flex items-center gap-3 flex-1">
          <div className="rounded-lg bg-purple-500/10 p-3">
            <Bot className="h-6 w-6 text-purple-500" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-2xl font-bold">{agent.name}</h1>
              <StatusBadge status={agent.status} />
            </div>
            <p className="text-muted-foreground capitalize">{agent.role}</p>
          </div>
        </div>
        <button
          onClick={toggleStatus}
          className="flex items-center gap-2 rounded-lg border px-4 py-2 text-sm hover:bg-muted"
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
      </div>

      {/* Details */}
      <div className="rounded-xl border bg-card p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold">Details</h2>
          {editing ? (
            <div className="flex gap-2">
              <button
                onClick={() => setEditing(false)}
                className="rounded-lg border px-3 py-1.5 text-sm hover:bg-muted"
              >
                Cancel
              </button>
              <button
                onClick={handleSave}
                className="flex items-center gap-2 rounded-lg bg-primary px-3 py-1.5 text-sm text-primary-foreground hover:bg-primary/90"
              >
                <Save className="h-4 w-4" /> Save
              </button>
            </div>
          ) : (
            <button
              onClick={() => setEditing(true)}
              className="rounded-lg border px-3 py-1.5 text-sm hover:bg-muted"
            >
              Edit
            </button>
          )}
        </div>

        {editing ? (
          <div className="space-y-4">
            <div>
              <label className="text-sm font-medium">Name</label>
              <input
                type="text"
                value={editForm.name}
                onChange={(e) => setEditForm({ ...editForm, name: e.target.value })}
                className="mt-1 w-full rounded-lg border bg-background px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="text-sm font-medium">Model</label>
              <select
                value={editForm.model}
                onChange={(e) => setEditForm({ ...editForm, model: e.target.value })}
                className="mt-1 w-full rounded-lg border bg-background px-3 py-2 text-sm"
              >
                {/* Keep current model as option even if not in available list */}
                {editForm.model && !availableModels.find(m => m.id === editForm.model) && (
                  <option value={editForm.model}>{editForm.model} (current)</option>
                )}
                {availableModels.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.name} ({m.provider})
                  </option>
                ))}
              </select>
              {availableModels.length === 0 && (
                <p className="mt-1 text-xs text-amber-500">
                  <Link href="/settings" className="underline">Go to Settings</Link> to configure more API keys
                </p>
              )}
            </div>
            <div>
              <label className="text-sm font-medium">Description</label>
              <textarea
                value={editForm.description}
                onChange={(e) => setEditForm({ ...editForm, description: e.target.value })}
                className="mt-1 w-full rounded-lg border bg-background px-3 py-2 text-sm"
                rows={3}
              />
            </div>
          </div>
        ) : (
          <dl className="space-y-3">
            <div className="flex justify-between">
              <dt className="text-muted-foreground">Model</dt>
              <dd className="font-mono text-sm">{agent.model}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-muted-foreground">Network</dt>
              <dd className="text-sm">{agent.network_id.slice(0, 8)}...</dd>
            </div>
            {agent.description && (
              <div className="flex justify-between">
                <dt className="text-muted-foreground">Description</dt>
                <dd className="text-sm text-right max-w-xs">{agent.description}</dd>
              </div>
            )}
            <div className="flex justify-between">
              <dt className="text-muted-foreground">Created</dt>
              <dd className="text-sm">{formatDate(agent.created_at)}</dd>
            </div>
          </dl>
        )}
      </div>

      {/* Tasks */}
      <div>
        <div className="flex items-center gap-2 mb-4">
          <ListTodo className="h-5 w-5" />
          <h2 className="text-lg font-semibold">Recent Tasks</h2>
        </div>
        {tasks.length === 0 ? (
          <div className="rounded-xl border border-dashed p-8 text-center">
            <p className="text-muted-foreground">No tasks assigned to this agent yet</p>
          </div>
        ) : (
          <div className="space-y-2">
            {tasks.slice(0, 10).map((task) => (
              <Link
                key={task.id}
                href={`/tasks/${task.id}`}
                className="flex items-center justify-between rounded-lg border p-3 transition-all hover:border-primary/50"
              >
                <div className="flex-1 min-w-0">
                  <p className="font-medium truncate">{task.name}</p>
                  <p className="text-xs text-muted-foreground">{formatDate(task.created_at)}</p>
                </div>
                <StatusBadge status={task.status} />
              </Link>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}


