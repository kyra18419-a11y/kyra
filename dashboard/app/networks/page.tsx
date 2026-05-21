'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { Plus, Building2, Bot, ListTodo, Trash2 } from 'lucide-react';
import { Network, fetchNetworks, createNetwork, deleteNetwork } from '@/lib/api';
import { formatDate } from '@/lib/utils';

export default function NetworksPage() {
  const [networks, setNetworks] = useState<Network[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [newName, setNewName] = useState('');
  const [newDesc, setNewDesc] = useState('');

  useEffect(() => {
    loadNetworks();
  }, []);

  async function loadNetworks() {
    try {
      const data = await fetchNetworks();
      setNetworks(data.items);
    } catch (error) {
      console.error('Failed to load networks:', error);
    } finally {
      setLoading(false);
    }
  }

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    try {
      await createNetwork({ name: newName, description: newDesc });
      setNewName('');
      setNewDesc('');
      setShowCreate(false);
      loadNetworks();
    } catch (error) {
      console.error('Failed to create network:', error);
    }
  }

  async function handleDelete(id: string) {
    if (!confirm('Are you sure you want to delete this network?')) return;
    try {
      await deleteNetwork(id);
      loadNetworks();
    } catch (error) {
      console.error('Failed to delete network:', error);
    }
  }

  return (
    <div className="space-y-6 animate-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Networks</h1>
          <p className="text-muted-foreground">Manage your workspaces</p>
        </div>
        <button
          onClick={() => setShowCreate(true)}
          className="flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
        >
          <Plus className="h-4 w-4" />
          New Network
        </button>
      </div>

      {/* Create Modal */}
      {showCreate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-background/80 backdrop-blur-sm">
          <div className="w-full max-w-md rounded-xl border bg-card p-6 shadow-lg">
            <h2 className="text-xl font-semibold mb-4">Create Network</h2>
            <form onSubmit={handleCreate} className="space-y-4">
              <div>
                <label className="text-sm font-medium">Name</label>
                <input
                  type="text"
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  className="mt-1 w-full rounded-lg border bg-background px-3 py-2 text-sm"
                  placeholder="My Workspace"
                  required
                />
              </div>
              <div>
                <label className="text-sm font-medium">Description</label>
                <textarea
                  value={newDesc}
                  onChange={(e) => setNewDesc(e.target.value)}
                  className="mt-1 w-full rounded-lg border bg-background px-3 py-2 text-sm"
                  placeholder="Optional description..."
                  rows={3}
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

      {/* Networks Grid */}
      {loading ? (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-48 animate-pulse rounded-xl border bg-muted" />
          ))}
        </div>
      ) : networks.length === 0 ? (
        <div className="flex flex-col items-center justify-center rounded-xl border border-dashed p-12">
          <Building2 className="h-12 w-12 text-muted-foreground mb-4" />
          <p className="text-muted-foreground">No networks yet</p>
          <button
            onClick={() => setShowCreate(true)}
            className="mt-4 text-primary hover:underline"
          >
            Create your first network
          </button>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {networks.map((network) => (
            <Link
              key={network.id}
              href={`/networks/${network.id}`}
              className="group rounded-xl border bg-card p-6 transition-all hover:border-primary/50 hover:shadow-lg"
            >
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-3">
                  <div className="rounded-lg bg-blue-500/10 p-2.5">
                    <Building2 className="h-5 w-5 text-blue-500" />
                  </div>
                  <div>
                    <h3 className="font-semibold group-hover:text-primary">
                      {network.name}
                    </h3>
                    <p className="text-sm text-muted-foreground">
                      {formatDate(network.created_at)}
                    </p>
                  </div>
                </div>
                <button
                  onClick={(e) => {
                    e.preventDefault();
                    handleDelete(network.id);
                  }}
                  className="rounded p-1 opacity-0 transition-opacity hover:bg-destructive/10 group-hover:opacity-100"
                >
                  <Trash2 className="h-4 w-4 text-destructive" />
                </button>
              </div>

              {network.description && (
                <p className="mt-3 text-sm text-muted-foreground line-clamp-2">
                  {network.description}
                </p>
              )}

              <div className="mt-4 flex gap-4 text-sm">
                <div className="flex items-center gap-1.5 text-muted-foreground">
                  <Bot className="h-4 w-4" />
                  <span>{network.agent_count} agents</span>
                </div>
                <div className="flex items-center gap-1.5 text-muted-foreground">
                  <ListTodo className="h-4 w-4" />
                  <span>{network.task_count} tasks</span>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}




