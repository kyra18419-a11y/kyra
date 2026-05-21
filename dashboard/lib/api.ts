const API_BASE = '/api/v1';

export interface Network {
  id: string;
  name: string;
  description?: string;
  agent_count: number;
  task_count: number;
  created_at: string;
  updated_at: string;
}

export interface Agent {
  id: string;
  name: string;
  description?: string;
  network_id: string;
  role: string;
  status: string;
  model: string;
  enabled_tools?: string[];
  specializations?: string[];
  system_prompt?: string;
  erc8004_chain?: string;
  erc8004_onchain_id?: number;
  erc8004_tx_hash?: string;
  erc8004_token_uri?: string;
  created_at: string;
  updated_at: string;
}

export interface AgentDeployResult {
  agent_id: string;
  chain: string;
  tx_hash: string;
  token_uri: string;
  onchain_agent_id?: number;
}

export interface AgentDeployStatus {
  agent_id: string;
  chain: string;
  tx_hash: string;
  status: 'pending' | 'success' | 'failed';
  block_number?: number;
  gas_used?: number;
  agent_id_onchain?: number;
}

export interface Task {
  id: string;
  name: string;
  description: string;
  network_id: string;
  agent_id?: string;
  status: string;
  result?: any;
  error?: string;
  started_at?: string;
  completed_at?: string;
  duration_seconds?: number;
  created_at: string;
  updated_at: string;
}

export interface Tool {
  id: string;
  name: string;
  display_name: string;
  description: string;
  category: string;
  is_enabled: boolean;
  is_builtin: boolean;
}

// API functions
export async function fetchNetworks(): Promise<{ items: Network[]; total: number }> {
  const res = await fetch(`${API_BASE}/networks`);
  if (!res.ok) throw new Error('Failed to fetch networks');
  return res.json();
}

export async function fetchNetwork(id: string): Promise<Network> {
  const res = await fetch(`${API_BASE}/networks/${id}`);
  if (!res.ok) throw new Error('Failed to fetch network');
  return res.json();
}

export async function createNetwork(data: { name: string; description?: string }): Promise<Network> {
  const res = await fetch(`${API_BASE}/networks`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error('Failed to create network');
  return res.json();
}

export async function deleteNetwork(id: string): Promise<void> {
  const res = await fetch(`${API_BASE}/networks/${id}`, { method: 'DELETE' });
  if (!res.ok) throw new Error('Failed to delete network');
}

export async function fetchAgents(networkId?: string): Promise<{ items: Agent[]; total: number }> {
  const url = networkId 
    ? `${API_BASE}/agents?network_id=${networkId}` 
    : `${API_BASE}/agents`;
  const res = await fetch(url);
  if (!res.ok) throw new Error('Failed to fetch agents');
  return res.json();
}

export async function fetchAgent(id: string): Promise<Agent> {
  const res = await fetch(`${API_BASE}/agents/${id}`);
  if (!res.ok) throw new Error('Failed to fetch agent');
  return res.json();
}

export async function createAgent(data: Partial<Agent>): Promise<Agent> {
  const res = await fetch(`${API_BASE}/agents`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error('Failed to create agent');
  return res.json();
}

export async function updateAgent(id: string, data: Partial<Agent>): Promise<Agent> {
  const res = await fetch(`${API_BASE}/agents/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error('Failed to update agent');
  return res.json();
}

export async function deleteAgent(id: string): Promise<void> {
  const res = await fetch(`${API_BASE}/agents/${id}`, { method: 'DELETE' });
  if (!res.ok) throw new Error('Failed to delete agent');
}

export async function sleepAgent(id: string): Promise<Agent> {
  const res = await fetch(`${API_BASE}/agents/${id}/sleep`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to sleep agent');
  return res.json();
}

export async function wakeAgent(id: string): Promise<Agent> {
  const res = await fetch(`${API_BASE}/agents/${id}/wake`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to wake agent');
  return res.json();
}

export async function deployAgentOnchain(id: string, chain: string, metadataUri?: string): Promise<AgentDeployResult> {
  const res = await fetch(`${API_BASE}/agents/${id}/deploy`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ chain, metadata_uri: metadataUri }),
    // Allow a long-running call for on-chain receipt
    signal: AbortSignal.timeout(180_000),
  });
  if (!res.ok) {
    const message = await res.text();
    throw new Error(`Failed to deploy agent: ${message}`);
  }
  return res.json();
}

export async function fetchDeployStatus(id: string, txHash: string, chain: string): Promise<AgentDeployStatus> {
  const url = `${API_BASE}/agents/${id}/deploy/status?tx_hash=${encodeURIComponent(txHash)}&chain=${encodeURIComponent(chain)}`;
  const res = await fetch(url, { signal: AbortSignal.timeout(30_000) });
  if (!res.ok) {
    const message = await res.text();
    throw new Error(`Failed to fetch deploy status: ${message}`);
  }
  const data = await res.json();
  return {
    agent_id: data.agent_id,
    chain: data.chain,
    tx_hash: data.tx_hash,
    status: data.status,
    block_number: data.block_number,
    gas_used: data.gas_used,
    agent_id_onchain: data.agent_id,
  };
}

export async function fetchTasks(params?: { 
  networkId?: string; 
  agentId?: string; 
  status?: string 
}): Promise<{ items: Task[]; total: number }> {
  const searchParams = new URLSearchParams();
  if (params?.networkId) searchParams.set('network_id', params.networkId);
  if (params?.agentId) searchParams.set('agent_id', params.agentId);
  if (params?.status) searchParams.set('status', params.status);
  
  const url = `${API_BASE}/tasks${searchParams.toString() ? '?' + searchParams : ''}`;
  const res = await fetch(url);
  if (!res.ok) throw new Error('Failed to fetch tasks');
  return res.json();
}

export async function fetchTask(id: string): Promise<Task> {
  const res = await fetch(`${API_BASE}/tasks/${id}`);
  if (!res.ok) throw new Error('Failed to fetch task');
  return res.json();
}

export async function createTask(data: { 
  description: string; 
  network_id: string;
  name?: string;
  agent_id?: string;
  run_mode?: 'direct' | 'decompose' | 'manual';
}): Promise<Task> {
  const res = await fetch(`${API_BASE}/tasks`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error('Failed to create task');
  return res.json();
}

export async function continueTask(id: string, message: string): Promise<Task> {
  const res = await fetch(`${API_BASE}/tasks/${id}/continue`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message }),
  });
  if (!res.ok) throw new Error('Failed to continue task');
  return res.json();
}

export async function cancelTask(id: string): Promise<Task> {
  const res = await fetch(`${API_BASE}/tasks/${id}/cancel`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to cancel task');
  return res.json();
}

export async function fetchTaskEvents(id: string): Promise<{ events: any[]; count: number }> {
  const res = await fetch(`${API_BASE}/tasks/${id}/events`);
  if (!res.ok) throw new Error('Failed to fetch task events');
  return res.json();
}

export async function fetchTools(): Promise<{ items: Tool[]; total: number }> {
  const res = await fetch(`${API_BASE}/tools`);
  if (!res.ok) throw new Error('Failed to fetch tools');
  return res.json();
}

// Workspace types
export interface FileEntry {
  name: string;
  type: 'file' | 'directory';
  path: string;
  size?: number;
  modified?: number;
  lines?: number;
  children?: FileEntry[];
  count?: number;
}

export interface WorkspaceInfo {
  path: string;
  workspace_root: string;
  entries: FileEntry[];
  count: number;
}

export interface FileContent {
  path: string;
  content: string;
  size: number;
  lines: number;
  info?: any;
}

// Workspace API functions
export async function fetchWorkspace(): Promise<WorkspaceInfo> {
  const res = await fetch(`${API_BASE}/workspace/`);
  if (!res.ok) throw new Error('Failed to fetch workspace');
  return res.json();
}

export async function browseDirectory(path: string = '.'): Promise<WorkspaceInfo> {
  const res = await fetch(`${API_BASE}/workspace/browse?path=${encodeURIComponent(path)}`);
  if (!res.ok) throw new Error('Failed to browse directory');
  return res.json();
}

export async function fetchWorkspaceTree(path: string = '.', maxDepth: number = 3): Promise<any> {
  const res = await fetch(`${API_BASE}/workspace/tree?path=${encodeURIComponent(path)}&max_depth=${maxDepth}`);
  if (!res.ok) throw new Error('Failed to fetch workspace tree');
  return res.json();
}

export async function fetchFileContent(path: string, startLine?: number, endLine?: number): Promise<FileContent> {
  let url = `${API_BASE}/workspace/file?path=${encodeURIComponent(path)}`;
  if (startLine !== undefined) url += `&start_line=${startLine}`;
  if (endLine !== undefined) url += `&end_line=${endLine}`;
  
  const res = await fetch(url);
  if (!res.ok) throw new Error('Failed to fetch file');
  return res.json();
}

export async function fetchFileInfo(path: string): Promise<any> {
  const res = await fetch(`${API_BASE}/workspace/file/info?path=${encodeURIComponent(path)}`);
  if (!res.ok) throw new Error('Failed to fetch file info');
  return res.json();
}

export async function createFile(path: string, content: string, append: boolean = false): Promise<any> {
  const res = await fetch(`${API_BASE}/workspace/file?path=${encodeURIComponent(path)}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ content, append }),
  });
  if (!res.ok) throw new Error('Failed to create file');
  return res.json();
}

export async function deleteWorkspaceFile(path: string): Promise<any> {
  const res = await fetch(`${API_BASE}/workspace/file?path=${encodeURIComponent(path)}`, { method: 'DELETE' });
  if (!res.ok) throw new Error('Failed to delete file');
  return res.json();
}

export async function createWorkspaceDirectory(path: string): Promise<any> {
  const res = await fetch(`${API_BASE}/workspace/directory?path=${encodeURIComponent(path)}`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to create directory');
  return res.json();
}

export async function deleteWorkspaceDirectory(path: string, recursive: boolean = false): Promise<any> {
  const res = await fetch(`${API_BASE}/workspace/directory?path=${encodeURIComponent(path)}&recursive=${recursive}`, { method: 'DELETE' });
  if (!res.ok) throw new Error('Failed to delete directory');
  return res.json();
}

// Subtask types
export interface Subtask {
  id: string;
  name: string;
  description: string;
  parent_task_id: string;
  assigned_agent_id?: string;
  depends_on: string[];
  status: string;
  order: number;
  result?: any;
  error?: string;
  started_at?: string;
  completed_at?: string;
  reviewed_by_agent_id?: string;
  review_notes?: string;
  review_status?: string;
  duration_seconds?: number;
  created_at: string;
  updated_at: string;
}

export interface AgentMessage {
  id: string;
  from_agent_id: string;
  to_agent_id?: string;
  task_id?: string;
  subtask_id?: string;
  network_id: string;
  message_type: string;
  subject?: string;
  content: string;
  extra_data?: any;
  reply_to_id?: string;
  thread_id?: string;
  is_read: boolean;
  is_resolved: boolean;
  priority: string;
  created_at: string;
  updated_at: string;
}

// Subtask API functions
export async function decomposeTask(taskId: string): Promise<{ task_id: string; subtasks: Subtask[]; total_subtasks: number }> {
  const res = await fetch(`${API_BASE}/tasks/${taskId}/decompose`, { method: 'POST' });
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: 'Failed to decompose task' }));
    throw new Error(error.detail || 'Failed to decompose task');
  }
  return res.json();
}

export async function fetchSubtasks(taskId: string): Promise<{ task_id: string; subtasks: Subtask[]; total: number }> {
  const res = await fetch(`${API_BASE}/tasks/${taskId}/subtasks`);
  if (!res.ok) throw new Error('Failed to fetch subtasks');
  return res.json();
}

export async function executeSubtask(taskId: string, subtaskId: string): Promise<Subtask> {
  const res = await fetch(`${API_BASE}/tasks/${taskId}/subtasks/${subtaskId}/execute`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to execute subtask');
  return res.json();
}

export async function requestSubtaskReview(taskId: string, subtaskId: string, reviewerAgentId?: string): Promise<any> {
  const url = reviewerAgentId 
    ? `${API_BASE}/tasks/${taskId}/subtasks/${subtaskId}/review?reviewer_agent_id=${reviewerAgentId}`
    : `${API_BASE}/tasks/${taskId}/subtasks/${subtaskId}/review`;
  const res = await fetch(url, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to request review');
  return res.json();
}

export async function runAllSubtasks(taskId: string): Promise<{ task_id: string; message: string; total_subtasks: number; status: string }> {
  const res = await fetch(`${API_BASE}/tasks/${taskId}/run-all`, { method: 'POST' });
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: 'Failed to run all subtasks' }));
    throw new Error(error.detail || 'Failed to run all subtasks');
  }
  return res.json();
}

// Agent Message API functions
export async function fetchTaskMessages(taskId: string): Promise<{ task_id: string; messages: AgentMessage[]; total: number }> {
  const res = await fetch(`${API_BASE}/tasks/${taskId}/messages`);
  if (!res.ok) throw new Error('Failed to fetch messages');
  return res.json();
}

// Config/Settings types
export interface AppConfig {
  host: string;
  port: number;
  debug: boolean;
  dashboard_port: number;
  default_model: string;
  max_workers: number;
  task_timeout: number;
  ollama_base_url: string;
  configured_providers: string[];
  api_keys: Record<string, boolean>;
  x402?: {
    enabled: boolean;
    configured: boolean;
    wallet_address?: string;
    facilitator_url: string;
  };
  erc8004?: {
    configured: boolean;
    wallet_address?: string;
    rpc: {
      eth_sepolia: string;
      base_sepolia: string;
    };
    ipfs: {
      configured: boolean;
      api_url: string;
      gateway_template: string;
    };
  };
}

export interface ModelInfo {
  id: string;
  name: string;
  provider: string;
  context: number;
  available: boolean;
  key_provider: string;
}

export interface ProviderInfo {
  name: string;
  configured: boolean;
  model_count: number;
  env_var: string;
}

// Config API functions
export async function fetchConfig(): Promise<AppConfig> {
  const res = await fetch(`${API_BASE}/config/`);
  if (!res.ok) throw new Error('Failed to fetch config');
  return res.json();
}

export async function fetchAvailableModels(provider?: string): Promise<{ models: ModelInfo[]; total: number; providers: string[] }> {
  const url = provider 
    ? `${API_BASE}/config/models?provider=${provider}`
    : `${API_BASE}/config/models`;
  const res = await fetch(url);
  if (!res.ok) throw new Error('Failed to fetch models');
  return res.json();
}

export async function fetchModelsByProvider(): Promise<{ providers: Record<string, ModelInfo[]>; configured_providers: string[] }> {
  const res = await fetch(`${API_BASE}/config/models/by-provider`);
  if (!res.ok) throw new Error('Failed to fetch models by provider');
  return res.json();
}

export async function fetchAllModels(): Promise<{ models: ModelInfo[]; total: number; configured_providers: string[] }> {
  const res = await fetch(`${API_BASE}/config/models/all`);
  if (!res.ok) throw new Error('Failed to fetch all models');
  return res.json();
}

export async function fetchProviders(): Promise<{ providers: ProviderInfo[]; total: number }> {
  const res = await fetch(`${API_BASE}/config/providers`);
  if (!res.ok) throw new Error('Failed to fetch providers');
  return res.json();
}

export async function reloadConfig(): Promise<{ success: boolean; message: string; configured_providers: string[] }> {
  const res = await fetch(`${API_BASE}/config/reload`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to reload config');
  return res.json();
}

export async function testModel(modelId: string): Promise<{ success: boolean; model: string; response?: string; error?: string; usage?: any }> {
  const res = await fetch(`${API_BASE}/config/test-model?model_id=${encodeURIComponent(modelId)}`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to test model');
  return res.json();
}

// MCP Server types
export interface MCPServer {
  id: string;
  name: string;
  description?: string;
  server_type: 'stdio' | 'sse' | 'http' | 'websocket';
  command?: string;
  args?: string[];
  env?: Record<string, string>;
  url?: string;
  auth_type?: string;
  auth_config?: Record<string, any>;
  status: 'disconnected' | 'connecting' | 'connected' | 'error';
  last_connected_at?: string;
  last_error?: string;
  available_tools?: MCPTool[];
  available_resources?: MCPResource[];
  available_prompts?: MCPPrompt[];
  is_enabled: boolean;
  auto_connect: boolean;
  timeout_seconds: number;
  created_at: string;
  updated_at: string;
}

export interface MCPTool {
  name: string;
  description?: string;
  input_schema?: Record<string, any>;
}

export interface MCPResource {
  uri: string;
  name?: string;
  description?: string;
  mime_type?: string;
}

export interface MCPPrompt {
  name: string;
  description?: string;
  arguments?: any[];
}

export interface MCPConnectionStatus {
  server_id: string;
  server_name: string;
  status: string;
  connected: boolean;
  tools_count: number;
  resources_count: number;
  prompts_count: number;
  last_error?: string;
}

// MCP Server API functions
export async function fetchMCPServers(): Promise<{ items: MCPServer[]; total: number }> {
  const res = await fetch(`${API_BASE}/mcp/`);
  if (!res.ok) throw new Error('Failed to fetch MCP servers');
  return res.json();
}

export async function fetchMCPServer(id: string): Promise<MCPServer> {
  const res = await fetch(`${API_BASE}/mcp/${id}`);
  if (!res.ok) throw new Error('Failed to fetch MCP server');
  return res.json();
}

export async function createMCPServer(data: {
  name: string;
  description?: string;
  server_type: string;
  command?: string;
  args?: string[];
  url?: string;
  auto_connect?: boolean;
}): Promise<MCPServer> {
  const res = await fetch(`${API_BASE}/mcp/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: 'Failed to create MCP server' }));
    throw new Error(error.detail || 'Failed to create MCP server');
  }
  return res.json();
}

export async function updateMCPServer(id: string, data: Partial<MCPServer>): Promise<MCPServer> {
  const res = await fetch(`${API_BASE}/mcp/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error('Failed to update MCP server');
  return res.json();
}

export async function deleteMCPServer(id: string): Promise<void> {
  const res = await fetch(`${API_BASE}/mcp/${id}`, { method: 'DELETE' });
  if (!res.ok) throw new Error('Failed to delete MCP server');
}

export async function connectMCPServer(id: string): Promise<MCPConnectionStatus> {
  const res = await fetch(`${API_BASE}/mcp/${id}/connect`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to connect to MCP server');
  return res.json();
}

export async function disconnectMCPServer(id: string): Promise<MCPConnectionStatus> {
  const res = await fetch(`${API_BASE}/mcp/${id}/disconnect`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to disconnect from MCP server');
  return res.json();
}

export async function refreshMCPServer(id: string): Promise<MCPConnectionStatus> {
  const res = await fetch(`${API_BASE}/mcp/${id}/refresh`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to refresh MCP server');
  return res.json();
}

export async function fetchMCPServerTools(id: string): Promise<{ server_id: string; server_name: string; tools: MCPTool[]; total: number }> {
  const res = await fetch(`${API_BASE}/mcp/${id}/tools`);
  if (!res.ok) throw new Error('Failed to fetch MCP server tools');
  return res.json();
}

export async function callMCPTool(serverId: string, toolName: string, args: Record<string, any>): Promise<{ success: boolean; server_id: string; tool_name: string; result?: any; error?: string }> {
  const res = await fetch(`${API_BASE}/mcp/${serverId}/tools/call`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ tool_name: toolName, arguments: args }),
  });
  if (!res.ok) throw new Error('Failed to call MCP tool');
  return res.json();
}

export async function fetchAllMCPTools(): Promise<{ tools: any[]; total: number }> {
  const res = await fetch(`${API_BASE}/mcp/tools/all`);
  if (!res.ok) throw new Error('Failed to fetch all MCP tools');
  return res.json();
}

// MCP Preset types
export interface MCPPresetConfigField {
  name: string;
  type: string;
  description: string;
  required?: boolean;
  default?: string;
}

export interface MCPPreset {
  id: string;
  name: string;
  description: string;
  category: string;
  server_type: string;
  command: string;
  args: string[];
  icon: string;
  tags: string[];
  requires_config: boolean;
  config_fields?: MCPPresetConfigField[];
  homepage?: string;
  popularity: number;
  is_installed: boolean;
}

export interface MCPPresetCategory {
  id: string;
  name: string;
  description: string;
  count: number;
}

// MCP Preset API functions
export async function fetchMCPPresets(params?: { category?: string; search?: string }): Promise<{ items: MCPPreset[]; total: number }> {
  const searchParams = new URLSearchParams();
  if (params?.category) searchParams.set('category', params.category);
  if (params?.search) searchParams.set('search', params.search);
  
  const url = `${API_BASE}/mcp/presets${searchParams.toString() ? '?' + searchParams : ''}`;
  const res = await fetch(url);
  if (!res.ok) throw new Error('Failed to fetch MCP presets');
  return res.json();
}

export async function fetchMCPPresetCategories(): Promise<{ categories: MCPPresetCategory[]; total: number }> {
  const res = await fetch(`${API_BASE}/mcp/presets/categories`);
  if (!res.ok) throw new Error('Failed to fetch preset categories');
  return res.json();
}

export async function fetchMCPPreset(presetId: string): Promise<MCPPreset> {
  const res = await fetch(`${API_BASE}/mcp/presets/${presetId}`);
  if (!res.ok) throw new Error('Failed to fetch preset');
  return res.json();
}

export async function installMCPPreset(presetId: string, config?: Record<string, string>, autoConnect: boolean = true): Promise<{
  success: boolean;
  server?: MCPServer;
  message: string;
  requires_config?: boolean;
  missing_config?: string[];
}> {
  const res = await fetch(`${API_BASE}/mcp/presets/install`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ preset_id: presetId, config, auto_connect: autoConnect }),
  });
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: 'Failed to install preset' }));
    throw new Error(error.detail || 'Failed to install preset');
  }
  return res.json();
}

export async function uninstallMCPPreset(presetId: string): Promise<{ success: boolean; message: string }> {
  const res = await fetch(`${API_BASE}/mcp/presets/${presetId}/uninstall`, { method: 'POST' });
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: 'Failed to uninstall preset' }));
    throw new Error(error.detail || 'Failed to uninstall preset');
  }
  return res.json();
}

export async function fetchInstalledPresets(): Promise<{
  installed: { preset_id: string; preset_name: string; server_id: string; status: string; tools_count: number; is_enabled: boolean }[];
  total: number;
}> {
  const res = await fetch(`${API_BASE}/mcp/presets/installed/`);
  if (!res.ok) throw new Error('Failed to fetch installed presets');
  return res.json();
}

// ============== X402 Types ==============

export interface X402WalletBalance {
  chain: string;
  chain_name: string;
  balance: string;
  balance_raw: string;
  token: string;
  chain_id: number;
  error?: string;
}

export interface X402WalletInfo {
  configured: boolean;
  enabled: boolean;
  address: string | null;
  facilitator_url: string;
  balances: X402WalletBalance[];
}

export interface X402Agent {
  id: string;
  name: string;
  description?: string;
  endpoint_url: string;
  method: string;  // "GET" or "POST"
  pay_to_address?: string;
  price: string;
  is_preset: boolean;
  preset_id?: string;
  is_enabled: boolean;
  last_used_at?: string;
  total_requests: number;
  total_spent_usd: number;
  icon?: string;
  category?: string;
  tags?: string;
  input_schema?: string;  // JSON string of input schema
  created_at: string;
  updated_at: string;
}

export interface X402PresetConfigField {
  name: string;
  type: string;
  description: string;
  required?: boolean;
  default?: string;
}

export interface ChainSupport {
  chain: string;
  network: string;  // "mainnet" or "testnet"
  token: string;
  chain_id?: number;
}

export interface InputField {
  name: string;
  type: string;  // "string", "number", "boolean", "array", "object"
  description: string;
  required?: boolean;
  default?: any;
  enum?: string[];
}

export interface X402Preset {
  id: string;
  name: string;
  description: string;
  category: string;
  endpoint_url: string;
  price: string;
  method: string;  // "GET" or "POST"
  icon: string;
  tags: string[];
  homepage?: string;
  docs_url?: string;
  is_installed: boolean;
  requires_config: boolean;
  config_fields?: X402PresetConfigField[];
  is_demo?: boolean;
  supported_chains?: ChainSupport[];
  facilitator?: string;
  input_schema?: InputField[];
}

export interface X402PresetCategory {
  id: string;
  name: string;
  description: string;
  count: number;
}

export interface X402ChatResponse {
  success: boolean;
  agent_id: string;
  message?: string;
  response?: string;
  error?: string;
  payment_made: boolean;
  amount_paid?: string;
  transaction_hash?: string;
}

export interface X402DiscoverResponse {
  success: boolean;
  url: string;
  is_x402: boolean;
  pay_to_address?: string;
  price?: string;
  accepts?: any[];
  error?: string;
}

// ============== X402 API Functions ==============

// Wallet
export async function fetchX402WalletInfo(): Promise<X402WalletInfo> {
  const res = await fetch(`${API_BASE}/x402/wallet`);
  if (!res.ok) throw new Error('Failed to fetch wallet info');
  return res.json();
}

// Agents
export async function fetchX402Agents(params?: { category?: string; enabled_only?: boolean }): Promise<{ items: X402Agent[]; total: number }> {
  const searchParams = new URLSearchParams();
  if (params?.category) searchParams.set('category', params.category);
  if (params?.enabled_only) searchParams.set('enabled_only', 'true');
  
  const url = `${API_BASE}/x402/agents${searchParams.toString() ? '?' + searchParams : ''}`;
  const res = await fetch(url);
  if (!res.ok) throw new Error('Failed to fetch X402 agents');
  return res.json();
}

export async function fetchX402Agent(id: string): Promise<X402Agent> {
  const res = await fetch(`${API_BASE}/x402/agents/${id}`);
  if (!res.ok) throw new Error('Failed to fetch X402 agent');
  return res.json();
}

export async function createX402Agent(data: {
  name: string;
  description?: string;
  endpoint_url: string;
  pay_to_address?: string;
  price?: string;
  icon?: string;
  category?: string;
  tags?: string;
}): Promise<X402Agent> {
  const res = await fetch(`${API_BASE}/x402/agents`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: 'Failed to create X402 agent' }));
    throw new Error(error.detail || 'Failed to create X402 agent');
  }
  return res.json();
}

export async function updateX402Agent(id: string, data: Partial<X402Agent>): Promise<X402Agent> {
  const res = await fetch(`${API_BASE}/x402/agents/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error('Failed to update X402 agent');
  return res.json();
}

export async function deleteX402Agent(id: string): Promise<void> {
  const res = await fetch(`${API_BASE}/x402/agents/${id}`, { method: 'DELETE' });
  if (!res.ok) throw new Error('Failed to delete X402 agent');
}

// Chat
export async function chatWithX402Agent(agentId: string, message: string, conversationId?: string): Promise<X402ChatResponse> {
  const res = await fetch(`${API_BASE}/x402/agents/${agentId}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, conversation_id: conversationId }),
  });
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: 'Failed to chat with agent' }));
    throw new Error(error.detail || 'Failed to chat with agent');
  }
  return res.json();
}

// Test connection
export async function testX402AgentConnection(agentId: string): Promise<{ success: boolean; message?: string; error?: string }> {
  const res = await fetch(`${API_BASE}/x402/agents/${agentId}/test`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to test agent connection');
  return res.json();
}

// Presets
export async function fetchX402Presets(params?: { category?: string; search?: string }): Promise<{ items: X402Preset[]; total: number }> {
  const searchParams = new URLSearchParams();
  if (params?.category) searchParams.set('category', params.category);
  if (params?.search) searchParams.set('search', params.search);
  
  const url = `${API_BASE}/x402/presets${searchParams.toString() ? '?' + searchParams : ''}`;
  const res = await fetch(url);
  if (!res.ok) throw new Error('Failed to fetch X402 presets');
  return res.json();
}

export async function fetchX402PresetCategories(): Promise<{ categories: X402PresetCategory[]; total: number }> {
  const res = await fetch(`${API_BASE}/x402/presets/categories`);
  if (!res.ok) throw new Error('Failed to fetch preset categories');
  return res.json();
}

export async function fetchX402Preset(presetId: string): Promise<X402Preset> {
  const res = await fetch(`${API_BASE}/x402/presets/${presetId}`);
  if (!res.ok) throw new Error('Failed to fetch preset');
  return res.json();
}

export async function installX402Preset(presetId: string, config?: Record<string, string>): Promise<{
  success: boolean;
  agent?: X402Agent;
  message: string;
  requires_config?: boolean;
  missing_config?: string[];
}> {
  const res = await fetch(`${API_BASE}/x402/presets/install`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ preset_id: presetId, config }),
  });
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: 'Failed to install preset' }));
    throw new Error(error.detail || 'Failed to install preset');
  }
  return res.json();
}

export async function uninstallX402Preset(presetId: string): Promise<{ success: boolean; message: string }> {
  const res = await fetch(`${API_BASE}/x402/presets/${presetId}/uninstall`, { method: 'POST' });
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: 'Failed to uninstall preset' }));
    throw new Error(error.detail || 'Failed to uninstall preset');
  }
  return res.json();
}

// Discovery
export async function discoverX402Endpoint(url: string): Promise<X402DiscoverResponse> {
  const res = await fetch(`${API_BASE}/x402/discover`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url }),
  });
  if (!res.ok) throw new Error('Failed to discover endpoint');
  return res.json();
}

