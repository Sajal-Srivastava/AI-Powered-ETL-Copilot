const BASE = '/api'

function headers(): HeadersInit {
  const token = localStorage.getItem('token')
  return token
    ? { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` }
    : { 'Content-Type': 'application/json' }
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    method,
    headers: headers(),
    body: body ? JSON.stringify(body) : undefined,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }
  if (res.status === 204) return undefined as T
  return res.json()
}

// ── Auth ─────────────────────────────────────────────────────
export const api = {
  login: (username_or_email: string, password: string) =>
    request<{ access_token: string; refresh_token: string }>('POST', '/v1/auth/login', { username_or_email, password }),

  register: (username: string, email: string, password: string, full_name?: string) =>
    request<{ id: string; username: string }>('POST', '/v1/auth/register', { username, email, password, full_name }),

  me: () => request<{ id: string; username: string; role: string; email: string; full_name: string }>('GET', '/v1/auth/me'),

  // ── Pipelines ──────────────────────────────────────────────
  getPipelines: (skip = 0, limit = 50) =>
    request<{ items: Pipeline[]; total: number }>('GET', `/v1/pipelines?skip=${skip}&limit=${limit}`),

  generatePipeline: (prompt: string, source_schema?: unknown) =>
    request<Pipeline>('POST', '/v1/prompts/generate', { prompt, source_schema }),

  activatePipeline: (id: string) =>
    request<Pipeline>('POST', `/v1/pipelines/${id}/activate`),

  executePipeline: (id: string) =>
    request<{ id: string }>('POST', `/v1/pipelines/${id}/execute`),

  deletePipeline: (id: string) =>
    request<void>('DELETE', `/v1/pipelines/${id}`),

  // ── Datasets ───────────────────────────────────────────────
  getDatasets: (skip = 0, limit = 50) =>
    request<{ items: Dataset[]; total: number }>('GET', `/v1/datasets?skip=${skip}&limit=${limit}`),

  // ── Executions ─────────────────────────────────────────────
  getExecutions: (pipeline_id?: string, skip = 0, limit = 50) => {
    const q = pipeline_id ? `&pipeline_id=${pipeline_id}` : ''
    return request<{ items: Execution[]; total: number }>('GET', `/v1/executions?skip=${skip}&limit=${limit}${q}`)
  },

  // ── SQL ────────────────────────────────────────────────────
  generateSql: (prompt: string, source_schema?: unknown) =>
    request<{ sql: string }>('POST', '/v1/prompts/sql', { prompt, source_schema }),

  // ── Admin ──────────────────────────────────────────────────
  getAllPipelines: (skip = 0, limit = 100) =>
    request<{ items: Pipeline[]; total: number }>('GET', `/v1/pipelines/all?skip=${skip}&limit=${limit}`),

  getUsers: () =>
    request<{ items: User[]; total: number }>('GET', '/v1/auth/users'),

  changeUserRole: (userId: string, role: string) =>
    request<User>('PATCH', `/v1/auth/users/${userId}/role`, { role }),
  // Pending approvals
  getPendingApprovals: () =>
    request<Execution[]>('GET', '/v1/executions/pending/approvals'),

  approveExecution: (executionId: string) =>
    request<{ execution_id: string; status: string; message: string }>('POST', `/v1/executions/${executionId}/approve`),

  rejectExecution: (executionId: string) =>
    request<{ execution_id: string; status: string; message: string }>('POST', `/v1/executions/${executionId}/reject`),

  // Pipeline collaborators
  getPipelineCollaborators: (pipelineId: string) =>
    request<Collaborator[]>('GET', `/v1/pipelines/${pipelineId}/collaborators`),

  addCollaborator: (pipelineId: string, userId: string) =>
    request<Collaborator>('POST', `/v1/pipelines/${pipelineId}/collaborators`, { user_id: userId }),

  removeCollaborator: (pipelineId: string, userId: string) =>
    request<void>('DELETE', `/v1/pipelines/${pipelineId}/collaborators/${userId}`),}

// ── Types ─────────────────────────────────────────────────────
export interface Pipeline {
  id: string
  name: string
  description?: string
  status: string
  pipeline_type: string
  schedule_interval?: string
  dag_id?: string
  generated_sql?: string
  generated_dag_code?: string
  transformation_config?: unknown
  validation_rules?: unknown
  created_at: string
}

export interface Dataset {
  id: string
  name: string
  format: string
  row_count?: number
  column_count?: number
  file_size_bytes?: number
  created_at: string
}

export interface Execution {
  id: string
  pipeline_id: string
  status: string
  started_at?: string
  completed_at?: string
  rows_processed?: number
  error_message?: string
  triggered_by?: string
  created_at?: string
}

export interface Collaborator {
  id: string
  pipeline_id: string
  user_id: string
  assigned_by?: string
  created_at: string
}

export interface User {
  id: string
  username: string
  email: string
  full_name?: string
  role: string
  is_active: boolean
  created_at: string
  last_login_at?: string
}
