'use client';

import { useEffect, useState, useRef } from 'react';
import { useParams, useRouter } from 'next/navigation';
import Link from 'next/link';
import { 
  ArrowLeft, RefreshCw, Send, XCircle, 
  Play, Wrench, MessageSquare, CheckCircle, 
  AlertCircle, Clock, Zap, GitBranch, Users,
  ChevronDown, ChevronRight, Bot, FileCheck,
  ThumbsUp, ThumbsDown, AlertTriangle
} from 'lucide-react';
import { 
  Task, Subtask, AgentMessage, Agent,
  fetchTask, continueTask, cancelTask, fetchTaskEvents,
  decomposeTask, fetchSubtasks, executeSubtask, requestSubtaskReview,
  fetchTaskMessages, fetchAgents, runAllSubtasks
} from '@/lib/api';
import { StatusBadge } from '@/components/status-badge';
import { formatDate, formatDuration, cn } from '@/lib/utils';
import { useWebSocket } from '@/hooks/use-websocket';

interface ExecutionEvent {
  event_type: string;
  timestamp: string;
  [key: string]: any;
}

export default function TaskDetailPage() {
  const params = useParams();
  const router = useRouter();
  const [task, setTask] = useState<Task | null>(null);
  const [loading, setLoading] = useState(true);
  const [continueMsg, setContinueMsg] = useState('');
  const [sending, setSending] = useState(false);
  const [executionEvents, setExecutionEvents] = useState<ExecutionEvent[]>([]);
  const [subtasks, setSubtasks] = useState<Subtask[]>([]);
  const [messages, setMessages] = useState<AgentMessage[]>([]);
  const [agents, setAgents] = useState<Agent[]>([]);
  const [activeTab, setActiveTab] = useState<'execution' | 'subtasks' | 'messages'>('execution');
  const [decomposing, setDecomposing] = useState(false);
  const [runningAll, setRunningAll] = useState(false);
  const [expandedSubtask, setExpandedSubtask] = useState<string | null>(null);
  const eventLogRef = useRef<HTMLDivElement>(null);
  const { lastMessage, subscribeToTask } = useWebSocket();

  useEffect(() => {
    loadTask();
    loadSubtasks();
    loadMessages();
    subscribeToTask(params.id as string);
  }, [params.id]);

  useEffect(() => {
    if (task?.network_id) {
      loadAgents();
    }
  }, [task?.network_id]);

  // Handle WebSocket messages
  useEffect(() => {
    if (lastMessage && lastMessage.task_id === params.id) {
      if (lastMessage.data?.event_type) {
        setExecutionEvents(prev => [...prev, lastMessage.data]);
        setTimeout(() => {
          eventLogRef.current?.scrollTo({
            top: eventLogRef.current.scrollHeight,
            behavior: 'smooth'
          });
        }, 100);
      }
      
      if (lastMessage.data?.status) {
        setTask(prev => prev ? { ...prev, status: lastMessage.data.status } : prev);
        if (lastMessage.data.status === 'completed' || lastMessage.data.status === 'failed') {
          loadTask();
          loadSubtasks();
          loadMessages();
        }
      }
    }
  }, [lastMessage, params.id]);

  // Poll for events
  useEffect(() => {
    const pollEvents = async () => {
      try {
        const data = await fetchTaskEvents(params.id as string);
        if (data.events && data.events.length > 0) {
          setExecutionEvents(prev => {
            const existing = new Set(prev.map(e => e.timestamp));
            const newEvents = data.events.filter((e: any) => !existing.has(e.timestamp));
            if (newEvents.length > 0) {
              return [...prev, ...newEvents];
            }
            return prev;
          });
        }
      } catch (error) {}
    };
    
    const interval = setInterval(() => {
      if (task?.status === 'running' || task?.status === 'decomposing') {
        pollEvents();
        loadSubtasks();
      }
    }, 2000);
    
    return () => clearInterval(interval);
  }, [params.id, task?.status]);

  async function loadTask() {
    try {
      const data = await fetchTask(params.id as string);
      setTask(data);
      if (data.result?.execution_log) {
        setExecutionEvents(data.result.execution_log.map((e: any) => ({
          event_type: e.type,
          timestamp: e.timestamp,
          ...e
        })));
      }
    } catch (error) {
      console.error('Failed to load task:', error);
    } finally {
      setLoading(false);
    }
  }

  async function loadSubtasks() {
    try {
      const data = await fetchSubtasks(params.id as string);
      setSubtasks(data.subtasks || []);
    } catch (error) {
      console.error('Failed to load subtasks:', error);
    }
  }

  async function loadMessages() {
    try {
      const data = await fetchTaskMessages(params.id as string);
      setMessages(data.messages || []);
    } catch (error) {
      console.error('Failed to load messages:', error);
    }
  }

  async function loadAgents() {
    if (!task?.network_id) return;
    try {
      const data = await fetchAgents(task.network_id);
      setAgents(data.items || []);
    } catch (error) {
      console.error('Failed to load agents:', error);
    }
  }

  async function handleDecompose() {
    if (!task) return;
    setDecomposing(true);
    try {
      await decomposeTask(task.id);
      loadTask();
      loadSubtasks();
      setActiveTab('subtasks');
    } catch (error: any) {
      console.error('Failed to decompose task:', error);
      alert(error.message || 'Failed to decompose task');
    } finally {
      setDecomposing(false);
    }
  }

  async function handleExecuteSubtask(subtaskId: string) {
    if (!task) return;
    try {
      await executeSubtask(task.id, subtaskId);
      loadSubtasks();
    } catch (error) {
      console.error('Failed to execute subtask:', error);
    }
  }

  async function handleRequestReview(subtaskId: string) {
    if (!task) return;
    try {
      await requestSubtaskReview(task.id, subtaskId);
      loadSubtasks();
      loadMessages();
    } catch (error) {
      console.error('Failed to request review:', error);
    }
  }

  async function handleRunAll() {
    if (!task) return;
    setRunningAll(true);
    try {
      await runAllSubtasks(task.id);
      loadTask();
      loadSubtasks();
      setActiveTab('subtasks');
    } catch (error: any) {
      console.error('Failed to run all subtasks:', error);
      alert(error.message || 'Failed to run all subtasks');
    } finally {
      setRunningAll(false);
    }
  }

  async function handleContinue(e: React.FormEvent) {
    e.preventDefault();
    if (!continueMsg.trim() || !task) return;
    
    setSending(true);
    try {
      await continueTask(task.id, continueMsg);
      setContinueMsg('');
      loadTask();
    } catch (error) {
      console.error('Failed to continue task:', error);
    } finally {
      setSending(false);
    }
  }

  async function handleCancel() {
    if (!task || !confirm('Cancel this task?')) return;
    try {
      await cancelTask(task.id);
      loadTask();
    } catch (error) {
      console.error('Failed to cancel task:', error);
    }
  }

  function getAgentName(agentId?: string) {
    if (!agentId) return 'Unassigned';
    const agent = agents.find(a => a.id === agentId);
    return agent?.name || agentId.slice(0, 8);
  }

  function getEventIcon(eventType: string) {
    switch (eventType) {
      case 'execution_started': return <Play className="h-4 w-4 text-blue-500" />;
      case 'llm_call_started': return <Zap className="h-4 w-4 text-amber-500" />;
      case 'llm_response': return <MessageSquare className="h-4 w-4 text-green-500" />;
      case 'tool_called': return <Wrench className="h-4 w-4 text-purple-500" />;
      case 'tool_result': return <CheckCircle className="h-4 w-4 text-emerald-500" />;
      case 'execution_completed': return <CheckCircle className="h-4 w-4 text-green-500" />;
      case 'iteration_started': return <Clock className="h-4 w-4 text-muted-foreground" />;
      default: return <AlertCircle className="h-4 w-4 text-muted-foreground" />;
    }
  }

  function getEventLabel(event: ExecutionEvent) {
    switch (event.event_type) {
      case 'execution_started':
        return `Started with ${event.agent_name || 'agent'} (${event.agent_model || 'unknown'})`;
      case 'llm_call_started':
        return `LLM call (iteration ${event.iteration || '?'})`;
      case 'llm_response':
        return `LLM responded (${event.usage?.total_tokens || '?'} tokens)`;
      case 'tool_called':
        return `Tool: ${event.tool}`;
      case 'tool_result':
        return `Result: ${event.success ? 'Success' : 'Error'}`;
      case 'execution_completed':
        return `Done (${event.total_iterations || '?'} iterations, ${event.total_tool_uses || 0} tools)`;
      case 'iteration_started':
        return `Iteration ${event.iteration}/${event.max_iterations}`;
      default:
        return event.event_type;
    }
  }

  function getSubtaskStatusColor(status: string) {
    switch (status) {
      case 'completed': case 'approved': return 'text-green-500 bg-green-500/10';
      case 'running': case 'assigned': return 'text-blue-500 bg-blue-500/10';
      case 'pending': return 'text-muted-foreground bg-muted';
      case 'failed': case 'rejected': return 'text-red-500 bg-red-500/10';
      case 'blocked': return 'text-amber-500 bg-amber-500/10';
      case 'needs_review': return 'text-purple-500 bg-purple-500/10';
      default: return 'text-muted-foreground bg-muted';
    }
  }

  function getMessageIcon(type: string) {
    switch (type) {
      case 'task_result': return <CheckCircle className="h-4 w-4 text-green-500" />;
      case 'review_request': return <FileCheck className="h-4 w-4 text-purple-500" />;
      case 'review_response': return <ThumbsUp className="h-4 w-4 text-blue-500" />;
      case 'issue': case 'conflict': return <AlertTriangle className="h-4 w-4 text-amber-500" />;
      case 'handoff': return <Users className="h-4 w-4 text-cyan-500" />;
      default: return <MessageSquare className="h-4 w-4 text-muted-foreground" />;
    }
  }

  if (loading) {
    return (
      <div className="space-y-6 animate-in">
        <div className="h-8 w-32 animate-pulse rounded bg-muted" />
        <div className="h-64 animate-pulse rounded-xl border bg-muted" />
      </div>
    );
  }

  if (!task) {
    return (
      <div className="flex flex-col items-center justify-center p-12">
        <p className="text-muted-foreground">Task not found</p>
        <Link href="/tasks" className="mt-4 text-primary hover:underline">
          Back to Tasks
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-in">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Link href="/tasks" className="rounded-lg border p-2 hover:bg-muted">
          <ArrowLeft className="h-4 w-4" />
        </Link>
        <div className="flex-1">
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold">{task.name || 'Task'}</h1>
            <StatusBadge status={task.status} />
          </div>
          <p className="text-sm text-muted-foreground">
            Created {formatDate(task.created_at)}
            {task.duration_seconds && ` • ${formatDuration(task.duration_seconds)}`}
          </p>
        </div>
        <div className="flex items-center gap-2">
          {subtasks.length === 0 && task.status === 'pending' && (
            <button
              onClick={handleDecompose}
              disabled={decomposing}
              className="flex items-center gap-2 rounded-lg bg-purple-600 px-3 py-2 text-sm text-white hover:bg-purple-700 disabled:opacity-50"
            >
              <GitBranch className="h-4 w-4" />
              {decomposing ? 'Decomposing...' : 'Decompose'}
            </button>
          )}
          <button onClick={() => { loadTask(); loadSubtasks(); loadMessages(); }} className="rounded-lg border px-3 py-2 hover:bg-muted">
            <RefreshCw className="h-4 w-4" />
          </button>
          {(task.status === 'pending' || task.status === 'running') && (
            <button
              onClick={handleCancel}
              className="flex items-center gap-2 rounded-lg border px-3 py-2 text-destructive hover:bg-destructive/10"
            >
              <XCircle className="h-4 w-4" />
              Cancel
            </button>
          )}
        </div>
      </div>

      {/* Description */}
      <div className="rounded-xl border bg-card p-6">
        <h2 className="text-sm font-medium text-muted-foreground mb-2">Description</h2>
        <p className="whitespace-pre-wrap">{task.description}</p>
      </div>

      {/* Tabs */}
      <div className="border-b">
        <nav className="flex gap-4">
          {[
            { id: 'execution', label: 'Execution Log', icon: Zap, count: executionEvents.length },
            { id: 'subtasks', label: 'Subtasks', icon: GitBranch, count: subtasks.length },
            { id: 'messages', label: 'Messages', icon: Users, count: messages.length },
          ].map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as any)}
              className={cn(
                'flex items-center gap-2 px-4 py-3 text-sm font-medium border-b-2 -mb-px transition-colors',
                activeTab === tab.id
                  ? 'border-primary text-primary'
                  : 'border-transparent text-muted-foreground hover:text-foreground'
              )}
            >
              <tab.icon className="h-4 w-4" />
              {tab.label}
              {tab.count > 0 && (
                <span className="rounded-full bg-muted px-2 py-0.5 text-xs">{tab.count}</span>
              )}
            </button>
          ))}
        </nav>
      </div>

      {/* Execution Log Tab */}
      {activeTab === 'execution' && (
        <div className="rounded-xl border bg-card overflow-hidden">
          <div className="border-b px-4 py-3 flex items-center justify-between">
            <h2 className="text-sm font-medium">Execution Log</h2>
            {(task.status === 'running' || task.status === 'decomposing') && (
              <div className="flex items-center gap-2">
                <div className="h-2 w-2 animate-pulse rounded-full bg-amber-500" />
                <span className="text-xs text-amber-500">Live</span>
              </div>
            )}
          </div>
          <div ref={eventLogRef} className="max-h-96 overflow-y-auto p-2 space-y-1">
            {executionEvents.length === 0 ? (
              <div className="flex items-center justify-center gap-2 py-8 text-muted-foreground">
                {task.status === 'running' ? (
                  <>
                    <div className="h-2 w-2 animate-pulse rounded-full bg-amber-500" />
                    <span>Waiting for events...</span>
                  </>
                ) : (
                  <span>No execution events</span>
                )}
              </div>
            ) : (
              executionEvents.map((event, i) => (
                <div key={i} className="flex items-start gap-3 rounded-lg px-3 py-2 hover:bg-muted/50 text-sm">
                  <div className="mt-0.5">{getEventIcon(event.event_type)}</div>
                  <div className="flex-1 min-w-0">
                    <p className="font-medium">{getEventLabel(event)}</p>
                    {event.response_preview && (
                      <p className="text-xs text-muted-foreground mt-1 line-clamp-2">
                        {event.response_preview}
                      </p>
                    )}
                    {event.arguments && Object.keys(event.arguments).length > 0 && (
                      <p className="text-xs text-muted-foreground mt-1 font-mono truncate">
                        {JSON.stringify(event.arguments)}
                      </p>
                    )}
                  </div>
                  <span className="text-xs text-muted-foreground shrink-0">
                    {new Date(event.timestamp).toLocaleTimeString()}
                  </span>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* Subtasks Tab */}
      {activeTab === 'subtasks' && (
        <div className="space-y-4">
          {subtasks.length === 0 ? (
            <div className="rounded-xl border bg-card p-8 text-center">
              <GitBranch className="h-12 w-12 mx-auto text-muted-foreground mb-4" />
              <h3 className="font-medium mb-2">No subtasks yet</h3>
              <p className="text-sm text-muted-foreground mb-4">
                Decompose this task to break it into smaller, manageable subtasks
              </p>
              {task.status === 'pending' && (
                <button
                  onClick={handleDecompose}
                  disabled={decomposing}
                  className="inline-flex items-center gap-2 rounded-lg bg-purple-600 px-4 py-2 text-sm text-white hover:bg-purple-700 disabled:opacity-50"
                >
                  <GitBranch className="h-4 w-4" />
                  {decomposing ? 'Decomposing...' : 'Decompose Task'}
                </button>
              )}
            </div>
          ) : (
            <div className="space-y-4">
              {/* Run All Header */}
              <div className="flex items-center justify-between rounded-xl border bg-card p-4">
                <div className="flex items-center gap-3">
                  <GitBranch className="h-5 w-5 text-purple-500" />
                  <div>
                    <h3 className="font-medium">{subtasks.length} Subtasks</h3>
                    <p className="text-xs text-muted-foreground">
                      {subtasks.filter(s => s.status === 'completed' || s.status === 'approved').length} completed, 
                      {' '}{subtasks.filter(s => s.status === 'running').length} running,
                      {' '}{subtasks.filter(s => s.status === 'pending' || s.status === 'assigned').length} pending
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  {subtasks.some(s => s.status === 'pending' || s.status === 'assigned') && (
                    <button
                      onClick={handleRunAll}
                      disabled={runningAll || task?.status === 'running'}
                      className="flex items-center gap-2 rounded-lg bg-green-600 px-4 py-2 text-sm text-white hover:bg-green-700 disabled:opacity-50"
                    >
                      <Play className="h-4 w-4" />
                      {runningAll ? 'Starting...' : 'Run All'}
                    </button>
                  )}
                </div>
              </div>
              
              {/* Subtasks List */}
              <div className="space-y-2">
              {subtasks.map((subtask, i) => (
                <div key={subtask.id} className="rounded-xl border bg-card overflow-hidden">
                  <div
                    className="flex items-center gap-4 p-4 cursor-pointer hover:bg-muted/50"
                    onClick={() => setExpandedSubtask(expandedSubtask === subtask.id ? null : subtask.id)}
                  >
                    {expandedSubtask === subtask.id ? (
                      <ChevronDown className="h-4 w-4 text-muted-foreground" />
                    ) : (
                      <ChevronRight className="h-4 w-4 text-muted-foreground" />
                    )}
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-muted-foreground">#{i + 1}</span>
                        <h3 className="font-medium truncate">{subtask.name}</h3>
                        <span className={cn(
                          'rounded-full px-2 py-0.5 text-xs font-medium',
                          getSubtaskStatusColor(subtask.status)
                        )}>
                          {subtask.status}
                        </span>
                      </div>
                      <p className="text-sm text-muted-foreground truncate mt-1">
                        {subtask.description}
                      </p>
                    </div>
                    <div className="flex items-center gap-2 text-sm text-muted-foreground">
                      <Bot className="h-4 w-4" />
                      <span>{getAgentName(subtask.assigned_agent_id)}</span>
                    </div>
                  </div>
                  
                  {expandedSubtask === subtask.id && (
                    <div className="border-t px-4 py-4 bg-muted/30 space-y-4">
                      <div>
                        <h4 className="text-xs font-medium text-muted-foreground mb-1">Description</h4>
                        <p className="text-sm">{subtask.description}</p>
                      </div>
                      
                      {subtask.depends_on && subtask.depends_on.length > 0 && (
                        <div>
                          <h4 className="text-xs font-medium text-muted-foreground mb-1">Dependencies</h4>
                          <p className="text-sm">Depends on subtasks: {subtask.depends_on.join(', ')}</p>
                        </div>
                      )}
                      
                      {subtask.result && (
                        <div>
                          <h4 className="text-xs font-medium text-muted-foreground mb-1">Result</h4>
                          <pre className="text-xs bg-muted rounded p-2 overflow-auto max-h-40">
                            {typeof subtask.result === 'string' 
                              ? subtask.result 
                              : JSON.stringify(subtask.result, null, 2)}
                          </pre>
                        </div>
                      )}
                      
                      {subtask.review_notes && (
                        <div>
                          <h4 className="text-xs font-medium text-muted-foreground mb-1">Review</h4>
                          <div className="flex items-center gap-2 mb-1">
                            {subtask.review_status === 'approved' ? (
                              <ThumbsUp className="h-4 w-4 text-green-500" />
                            ) : (
                              <ThumbsDown className="h-4 w-4 text-red-500" />
                            )}
                            <span className="text-sm font-medium">
                              {subtask.review_status === 'approved' ? 'Approved' : 'Rejected'}
                            </span>
                            <span className="text-xs text-muted-foreground">
                              by {getAgentName(subtask.reviewed_by_agent_id)}
                            </span>
                          </div>
                          <pre className="text-xs bg-muted rounded p-2 overflow-auto max-h-40">
                            {subtask.review_notes}
                          </pre>
                        </div>
                      )}
                      
                      <div className="flex gap-2 pt-2">
                        {subtask.status === 'assigned' && (
                          <button
                            onClick={() => handleExecuteSubtask(subtask.id)}
                            className="flex items-center gap-2 rounded-lg bg-blue-600 px-3 py-1.5 text-xs text-white hover:bg-blue-700"
                          >
                            <Play className="h-3 w-3" />
                            Execute
                          </button>
                        )}
                        {subtask.status === 'completed' && (
                          <button
                            onClick={() => handleRequestReview(subtask.id)}
                            className="flex items-center gap-2 rounded-lg bg-purple-600 px-3 py-1.5 text-xs text-white hover:bg-purple-700"
                          >
                            <FileCheck className="h-3 w-3" />
                            Request Review
                          </button>
                        )}
                      </div>
                    </div>
                  )}
                </div>
              ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Messages Tab */}
      {activeTab === 'messages' && (
        <div className="rounded-xl border bg-card overflow-hidden">
          <div className="border-b px-4 py-3">
            <h2 className="text-sm font-medium">Agent Communication</h2>
          </div>
          <div className="max-h-96 overflow-y-auto">
            {messages.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-12 text-muted-foreground">
                <Users className="h-12 w-12 mb-4 opacity-50" />
                <p>No messages yet</p>
                <p className="text-xs mt-1">Agents will communicate here during collaboration</p>
              </div>
            ) : (
              <div className="divide-y">
                {messages.map(msg => (
                  <div key={msg.id} className="p-4 hover:bg-muted/30">
                    <div className="flex items-start gap-3">
                      <div className="mt-1">{getMessageIcon(msg.message_type)}</div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-1">
                          <span className="font-medium text-sm">
                            {getAgentName(msg.from_agent_id)}
                          </span>
                          {msg.to_agent_id && (
                            <>
                              <span className="text-muted-foreground">→</span>
                              <span className="text-sm">{getAgentName(msg.to_agent_id)}</span>
                            </>
                          )}
                          <span className={cn(
                            'rounded-full px-2 py-0.5 text-xs',
                            msg.priority === 'high' || msg.priority === 'urgent'
                              ? 'bg-red-500/10 text-red-500'
                              : 'bg-muted text-muted-foreground'
                          )}>
                            {msg.message_type.replace('_', ' ')}
                          </span>
                        </div>
                        {msg.subject && (
                          <p className="font-medium text-sm mb-1">{msg.subject}</p>
                        )}
                        <p className="text-sm text-muted-foreground whitespace-pre-wrap">
                          {msg.content}
                        </p>
                        <p className="text-xs text-muted-foreground mt-2">
                          {formatDate(msg.created_at)}
                        </p>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tool Uses Summary */}
      {task.result?.tool_uses && task.result.tool_uses.length > 0 && (
        <div className="rounded-xl border bg-card p-6">
          <h2 className="text-sm font-medium text-muted-foreground mb-3">Tool Uses</h2>
          <div className="space-y-2">
            {task.result.tool_uses.map((use: any, i: number) => (
              <div key={i} className="rounded-lg border p-3">
                <div className="flex items-center gap-2 mb-2">
                  <Wrench className="h-4 w-4 text-purple-500" />
                  <span className="font-medium">{use.tool}</span>
                </div>
                {use.arguments && Object.keys(use.arguments).length > 0 && (
                  <pre className="text-xs bg-muted rounded p-2 overflow-auto max-h-32">
                    {JSON.stringify(use.arguments, null, 2)}
                  </pre>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Result */}
      {task.result && task.result.output && (
        <div className="rounded-xl border bg-card p-6">
          <h2 className="text-sm font-medium text-muted-foreground mb-2">Result</h2>
          <pre className="whitespace-pre-wrap font-sans text-sm">
            {task.result.output}
          </pre>
        </div>
      )}

      {/* Error */}
      {task.error && (
        <div className="rounded-xl border border-destructive/50 bg-destructive/5 p-6">
          <h2 className="text-sm font-medium text-destructive mb-2">Error</h2>
          <pre className="text-sm text-destructive whitespace-pre-wrap">
            {task.error}
          </pre>
        </div>
      )}

      {/* Continue Form */}
      {(task.status === 'completed' || task.status === 'failed') && (
        <div className="rounded-xl border bg-card p-6">
          <h2 className="text-sm font-medium text-muted-foreground mb-2">Continue Task</h2>
          <form onSubmit={handleContinue} className="flex gap-2">
            <input
              type="text"
              value={continueMsg}
              onChange={(e) => setContinueMsg(e.target.value)}
              placeholder="Add follow-up instructions..."
              className="flex-1 rounded-lg border bg-background px-4 py-2 text-sm"
            />
            <button
              type="submit"
              disabled={!continueMsg.trim() || sending}
              className="flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm text-primary-foreground hover:bg-primary/90 disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
              Continue
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
