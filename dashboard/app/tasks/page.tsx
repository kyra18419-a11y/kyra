'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { Plus, ListTodo, Play, XCircle, RefreshCw, GitBranch, Clock, Loader2, Sparkles } from 'lucide-react';
import { Task, Network, fetchTasks, fetchNetworks, createTask, cancelTask, decomposeTask } from '@/lib/api';
import { StatusBadge } from '@/components/status-badge';
import { formatDate, formatDuration } from '@/lib/utils';

export default function TasksPage() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [networks, setNetworks] = useState<Network[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [creating, setCreating] = useState(false);
  const [createStatus, setCreateStatus] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [form, setForm] = useState({
    description: '',
    network_id: '',
    name: '',
    run_mode: 'decompose' as 'direct' | 'decompose' | 'manual',
  });

  useEffect(() => {
    loadData();
    // Poll for updates every 5 seconds
    const interval = setInterval(() => loadTasks(), 5000);
    return () => clearInterval(interval);
  }, [statusFilter]);

  async function loadData() {
    try {
      const [tasksData, networksData] = await Promise.all([
        fetchTasks({ status: statusFilter || undefined }),
        fetchNetworks(),
      ]);
      setTasks(tasksData.items);
      setNetworks(networksData.items);
      if (networksData.items.length > 0 && !form.network_id) {
        setForm(f => ({ ...f, network_id: networksData.items[0].id }));
      }
    } catch (error) {
      console.error('Failed to load data:', error);
    } finally {
      setLoading(false);
    }
  }

  async function loadTasks() {
    try {
      const tasksData = await fetchTasks({ status: statusFilter || undefined });
      setTasks(tasksData.items);
    } catch (error) {
      console.error('Failed to refresh tasks:', error);
    }
  }

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    setCreating(true);
    
    try {
      if (form.run_mode === 'decompose') {
        setCreateStatus('Creating task...');
        await new Promise(r => setTimeout(r, 300));
        setCreateStatus('Analyzing task description...');
        await new Promise(r => setTimeout(r, 500));
        setCreateStatus('Breaking into subtasks with AI...');
      } else if (form.run_mode === 'direct') {
        setCreateStatus('Creating and starting task...');
      } else {
        setCreateStatus('Creating task...');
      }
      
      await createTask(form);
      
      if (form.run_mode === 'decompose') {
        setCreateStatus('Assigning agents to subtasks...');
        await new Promise(r => setTimeout(r, 300));
        setCreateStatus('Task decomposed successfully!');
        await new Promise(r => setTimeout(r, 500));
      }
      
      setForm({ description: '', network_id: networks[0]?.id || '', name: '', run_mode: 'decompose' });
      setShowCreate(false);
      setCreateStatus('');
      loadTasks();
    } catch (error: any) {
      console.error('Failed to create task:', error);
      setCreateStatus(`Error: ${error.message || 'Failed to create task'}`);
      await new Promise(r => setTimeout(r, 2000));
      setCreateStatus('');
    } finally {
      setCreating(false);
    }
  }

  async function handleCancel(id: string) {
    if (!confirm('Are you sure you want to cancel this task?')) return;
    try {
      await cancelTask(id);
      loadTasks();
    } catch (error) {
      console.error('Failed to cancel task:', error);
    }
  }

  const statusOptions = ['', 'pending', 'decomposing', 'ready', 'running', 'in_review', 'completed', 'failed', 'cancelled'];

  async function handleDecompose(taskId: string) {
    try {
      await decomposeTask(taskId);
      loadTasks();
    } catch (error: any) {
      console.error('Failed to decompose:', error);
      alert(error.message || 'Failed to decompose task');
    }
  }

  return (
    <div className="space-y-6 animate-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Tasks</h1>
          <p className="text-muted-foreground">Monitor and manage tasks</p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-lg border bg-background px-3 py-2 text-sm"
          >
            <option value="">All Status</option>
            {statusOptions.slice(1).map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
          <button
            onClick={() => loadTasks()}
            className="rounded-lg border px-3 py-2 hover:bg-muted"
          >
            <RefreshCw className="h-4 w-4" />
          </button>
          <button
            onClick={() => setShowCreate(true)}
            className="flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
            disabled={networks.length === 0}
          >
            <Plus className="h-4 w-4" />
            New Task
          </button>
        </div>
      </div>

      {/* Create Modal */}
      {showCreate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-background/80 backdrop-blur-sm">
          <div className="w-full max-w-lg rounded-xl border bg-card p-6 shadow-lg relative overflow-hidden">
            {/* Loading Overlay */}
            {creating && (
              <div className="absolute inset-0 bg-card/95 backdrop-blur-sm flex flex-col items-center justify-center z-10">
                <div className="flex flex-col items-center gap-4">
                  {form.run_mode === 'decompose' ? (
                    <div className="relative">
                      <GitBranch className="h-12 w-12 text-purple-500" />
                      <Sparkles className="h-5 w-5 text-amber-400 absolute -top-1 -right-1 animate-pulse" />
                    </div>
                  ) : (
                    <Loader2 className="h-12 w-12 text-primary animate-spin" />
                  )}
                  <div className="text-center">
                    <p className="font-medium text-lg">
                      {form.run_mode === 'decompose' ? 'Decomposing Task' : 'Creating Task'}
                    </p>
                    <p className="text-sm text-muted-foreground mt-1 animate-pulse">
                      {createStatus || 'Please wait...'}
                    </p>
                  </div>
                  {form.run_mode === 'decompose' && (
                    <div className="flex gap-1 mt-2">
                      <div className="w-2 h-2 rounded-full bg-purple-500 animate-bounce" style={{ animationDelay: '0ms' }} />
                      <div className="w-2 h-2 rounded-full bg-purple-500 animate-bounce" style={{ animationDelay: '150ms' }} />
                      <div className="w-2 h-2 rounded-full bg-purple-500 animate-bounce" style={{ animationDelay: '300ms' }} />
                    </div>
                  )}
                </div>
              </div>
            )}
            
            <h2 className="text-xl font-semibold mb-4">Create Task</h2>
            <form onSubmit={handleCreate} className="space-y-4">
              <div>
                <label className="text-sm font-medium">Network</label>
                <select
                  value={form.network_id}
                  onChange={(e) => setForm({ ...form, network_id: e.target.value })}
                  className="mt-1 w-full rounded-lg border bg-background px-3 py-2 text-sm disabled:opacity-50"
                  required
                  disabled={creating}
                >
                  {networks.map((o) => (
                    <option key={o.id} value={o.id}>{o.name}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="text-sm font-medium">Task Name (optional)</label>
                <input
                  type="text"
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  className="mt-1 w-full rounded-lg border bg-background px-3 py-2 text-sm disabled:opacity-50"
                  placeholder="Auto-generated from description"
                  disabled={creating}
                />
              </div>
              <div>
                <label className="text-sm font-medium">Description</label>
                <textarea
                  value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                  className="mt-1 w-full rounded-lg border bg-background px-3 py-2 text-sm disabled:opacity-50"
                  placeholder="Describe what you want the agent to do..."
                  rows={4}
                  required
                  disabled={creating}
                />
              </div>
              <div>
                <label className="text-sm font-medium">Execution Mode</label>
                <div className="mt-2 grid grid-cols-3 gap-2">
                  <button
                    type="button"
                    onClick={() => setForm({ ...form, run_mode: 'decompose' })}
                    disabled={creating}
                    className={`flex flex-col items-center gap-1 rounded-lg border p-3 text-xs transition-all disabled:opacity-50 ${
                      form.run_mode === 'decompose' 
                        ? 'border-purple-500 bg-purple-500/10 text-purple-500' 
                        : 'hover:bg-muted'
                    }`}
                  >
                    <GitBranch className="h-5 w-5" />
                    <span className="font-medium">Decompose</span>
                    <span className="text-muted-foreground text-center">Break into subtasks</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => setForm({ ...form, run_mode: 'direct' })}
                    disabled={creating}
                    className={`flex flex-col items-center gap-1 rounded-lg border p-3 text-xs transition-all disabled:opacity-50 ${
                      form.run_mode === 'direct' 
                        ? 'border-blue-500 bg-blue-500/10 text-blue-500' 
                        : 'hover:bg-muted'
                    }`}
                  >
                    <Play className="h-5 w-5" />
                    <span className="font-medium">Direct</span>
                    <span className="text-muted-foreground text-center">Single agent</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => setForm({ ...form, run_mode: 'manual' })}
                    disabled={creating}
                    className={`flex flex-col items-center gap-1 rounded-lg border p-3 text-xs transition-all disabled:opacity-50 ${
                      form.run_mode === 'manual' 
                        ? 'border-amber-500 bg-amber-500/10 text-amber-500' 
                        : 'hover:bg-muted'
                    }`}
                  >
                    <Clock className="h-5 w-5" />
                    <span className="font-medium">Manual</span>
                    <span className="text-muted-foreground text-center">Run later</span>
                  </button>
                </div>
              </div>
              <div className="flex gap-2 justify-end">
                <button
                  type="button"
                  onClick={() => setShowCreate(false)}
                  disabled={creating}
                  className="rounded-lg border px-4 py-2 text-sm hover:bg-muted disabled:opacity-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={creating}
                  className={`flex items-center gap-2 rounded-lg px-4 py-2 text-sm text-white disabled:opacity-50 ${
                    form.run_mode === 'decompose' 
                      ? 'bg-purple-600 hover:bg-purple-700' 
                      : form.run_mode === 'direct' 
                        ? 'bg-blue-600 hover:bg-blue-700'
                        : 'bg-amber-600 hover:bg-amber-700'
                  }`}
                >
                  {creating ? (
                    <><Loader2 className="h-4 w-4 animate-spin" /> Creating...</>
                  ) : (
                    <>
                      {form.run_mode === 'decompose' && <><GitBranch className="h-4 w-4" /> Decompose & Create</>}
                      {form.run_mode === 'direct' && <><Play className="h-4 w-4" /> Create & Run</>}
                      {form.run_mode === 'manual' && <><Plus className="h-4 w-4" /> Create Task</>}
                    </>
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Tasks List */}
      {loading ? (
        <div className="space-y-4">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-24 animate-pulse rounded-xl border bg-muted" />
          ))}
        </div>
      ) : networks.length === 0 ? (
        <div className="flex flex-col items-center justify-center rounded-xl border border-dashed p-12">
          <ListTodo className="h-12 w-12 text-muted-foreground mb-4" />
          <p className="text-muted-foreground">Create an network first</p>
          <Link href="/networks" className="mt-4 text-primary hover:underline">
            Go to Networks
          </Link>
        </div>
      ) : tasks.length === 0 ? (
        <div className="flex flex-col items-center justify-center rounded-xl border border-dashed p-12">
          <ListTodo className="h-12 w-12 text-muted-foreground mb-4" />
          <p className="text-muted-foreground">No tasks yet</p>
          <button
            onClick={() => setShowCreate(true)}
            className="mt-4 text-primary hover:underline"
          >
            Create your first task
          </button>
        </div>
      ) : (
        <div className="space-y-4">
          {tasks.map((task) => (
            <Link
              key={task.id}
              href={`/tasks/${task.id}`}
              className="block rounded-xl border bg-card p-4 transition-all hover:border-primary/50 hover:shadow-lg"
            >
              <div className="flex items-start justify-between gap-4">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <h3 className="font-semibold truncate">{task.name}</h3>
                    <StatusBadge status={task.status} />
                  </div>
                  <p className="mt-1 text-sm text-muted-foreground line-clamp-2">
                    {task.description}
                  </p>
                  <div className="mt-2 flex items-center gap-4 text-xs text-muted-foreground">
                    <span>{formatDate(task.created_at)}</span>
                    {task.duration_seconds && (
                      <span>Duration: {formatDuration(task.duration_seconds)}</span>
                    )}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  {task.status === 'pending' && (
                    <button
                      onClick={(e) => {
                        e.preventDefault();
                        handleDecompose(task.id);
                      }}
                      className="flex items-center gap-1 rounded-lg border border-purple-500/50 px-3 py-1.5 text-xs text-purple-500 hover:bg-purple-500/10"
                      title="Break into subtasks"
                    >
                      <GitBranch className="h-3 w-3" />
                      Decompose
                    </button>
                  )}
                  {(task.status === 'pending' || task.status === 'running' || task.status === 'decomposing') && (
                    <button
                      onClick={(e) => {
                        e.preventDefault();
                        handleCancel(task.id);
                      }}
                      className="rounded-lg border px-3 py-1.5 text-sm hover:bg-destructive/10 hover:border-destructive/50"
                    >
                      <XCircle className="h-4 w-4 text-destructive" />
                    </button>
                  )}
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}


