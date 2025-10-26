// API Gateway base URL configuration
// Auth endpoints: /v1/auth/* (login, register) - proxied by nginx to API Gateway
// API endpoints: /api/* becomes API_GATEWAY_URL + /orchestrator/* (e.g., /api/orchestrator/*)
// nginx routes:
//   - /v1 → apigateway:8000/v1
//   - /api → apigateway:8000/api
const API_GATEWAY_URL = import.meta.env.VITE_API_URL || '/api';
// fetchWithAuth prepends API_GATEWAY_URL to relative paths
// Example: fetchWithAuth('/orchestrator/providers') → fetch('/api/orchestrator/providers')

let authToken: string | null = localStorage.getItem('authToken');

export const setAuthToken = (token: string | null) => {
  authToken = token;
  if (token) {
    localStorage.setItem('authToken', token);
  } else {
    localStorage.removeItem('authToken');
  }
};

export const getAuthToken = () => authToken;

// Chatbot
export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
}

export interface ChatRequest {
  messages: ChatMessage[];
  task_type: 'sql_template' | 'feature_mapping' | 'rule_json';
  context?: string;
}

export interface ChatResponse {
  message: string;
  token_usage?: {
    prompt_tokens: number;
    completion_tokens: number;
  };
}

export const chatCompletion = async (request: ChatRequest): Promise<ChatResponse> => {
  return fetchWithAuth('/orchestrator/chatbot/chat', {
    method: 'POST',
    body: JSON.stringify(request),
  });
};

const fetchWithAuth = async (url: string, options: RequestInit = {}) => {
  const headers: HeadersInit = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };

  // Use Bearer token for API Gateway authentication
  if (authToken) {
    headers['Authorization'] = `Bearer ${authToken}`;
  }

  const response = await fetch(`${API_GATEWAY_URL}${url}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ 
      status: 'error',
      message: 'Request failed' 
    }));
    throw new Error(error.message || error.detail || 'Request failed');
  }

  return response.json();
};

// Auth - Login through API Gateway (public endpoint)
export const login = async (username: string, password: string) => {
  const response = await fetch('/v1/auth/login', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ username, password }),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ 
      detail: 'Login failed' 
    }));
    throw new Error(error.detail || error.message || 'Login failed');
  }

  const data = await response.json();
  // Store the access token
  if (data.access_token) {
    setAuthToken(data.access_token);
  }
  return data;
};

export const register = async (data: {
  username: string;
  email: string;
  full_name: string;
  password: string;
  phone_number?: string;
}) => {
  const response = await fetch('/v1/register', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ 
      detail: 'Registration failed' 
    }));
    throw new Error(error.detail || error.message || 'Registration failed');
  }

  return response.json();
};

// Dashboard
export const getDashboardSummary = async () => {
  return fetchWithAuth('/orchestrator/metrics/summary');
};

// Providers
export const getProviders = async () => {
  return fetchWithAuth('/orchestrator/providers');
};

export const createProvider = async (data: any) => {
  return fetchWithAuth('/orchestrator/providers', {
    method: 'POST',
    body: JSON.stringify(data),
  });
};

export const updateProvider = async (name: string, data: any) => {
  return fetchWithAuth(`/orchestrator/providers/${name}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  });
};

export const deleteProvider = async (name: string) => {
  return fetchWithAuth(`/orchestrator/providers/${name}`, {
    method: 'DELETE',
  });
};

export const toggleProvider = async (name: string) => {
  return fetchWithAuth(`/orchestrator/providers/${name}/toggle`, {
    method: 'PATCH',
  });
};

export const testDatabaseConnection = async (name: string) => {
  return fetchWithAuth(`/orchestrator/providers/${name}/test-connection`, {
    method: 'POST',
  });
};

// Rules
export const getRules = async () => {
  return fetchWithAuth('/orchestrator/rules');
};

export const createRule = async (data: any) => {
  return fetchWithAuth('/orchestrator/rules', {
    method: 'POST',
    body: JSON.stringify(data),
  });
};

export const publishRule = async (ruleId: string) => {
  return fetchWithAuth(`/orchestrator/rules/${ruleId}/publish`, {
    method: 'POST',
  });
};

export const evaluateRule = async (ruleId: string, data: any) => {
  return fetchWithAuth(`/orchestrator/rules/${ruleId}/evaluate`, {
    method: 'POST',
    body: JSON.stringify(data),
  });
};

export const deleteRule = async (ruleId: string) => {
  return fetchWithAuth(`/orchestrator/rules/${ruleId}`, {
    method: 'DELETE',
  });
};

// Alerts
export const getAlerts = async (params?: Record<string, any>) => {
  const query = params ? '?' + new URLSearchParams(params).toString() : '';
  return fetchWithAuth(`/orchestrator/alerts${query}`);
};

export const createAlert = async (data: any) => {
  return fetchWithAuth('/orchestrator/alerts', {
    method: 'POST',
    body: JSON.stringify(data),
  });
};

export const assignAlert = async (alertId: string, assignedTo: string) => {
  return fetchWithAuth(`/orchestrator/alerts/${alertId}/assign`, {
    method: 'POST',
    body: JSON.stringify({ assigned_to: assignedTo }),
  });
};

export const addAlertNote = async (alertId: string, noteText: string, createdBy: string) => {
  return fetchWithAuth(`/orchestrator/alerts/${alertId}/notes`, {
    method: 'POST',
    body: JSON.stringify({ note_text: noteText, note_type: 'comment', created_by: createdBy }),
  });
};

export const closeAlert = async (alertId: string) => {
  return fetchWithAuth(`/orchestrator/alerts/${alertId}/close`, {
    method: 'PATCH',
  });
};

// Cases
export const getCases = async (params?: Record<string, any>) => {
  const query = params ? '?' + new URLSearchParams(params).toString() : '';
  return fetchWithAuth(`/orchestrator/cases${query}`);
};

export const getCase = async (caseId: string) => {
  return fetchWithAuth(`/orchestrator/cases/${caseId}`);
};

export const createCase = async (data: any) => {
  return fetchWithAuth('/orchestrator/cases', {
    method: 'POST',
    body: JSON.stringify(data),
  });
};

export const updateCase = async (caseId: string, data: any, updatedBy: string) => {
  return fetchWithAuth(`/orchestrator/cases/${caseId}?updated_by=${updatedBy}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  });
};

export const assignCase = async (caseId: string, assignedTo: string, assignedBy: string) => {
  return fetchWithAuth(`/orchestrator/cases/${caseId}/assign`, {
    method: 'POST',
    body: JSON.stringify({ assigned_to: assignedTo, assigned_by: assignedBy }),
  });
};

export const addCaseNote = async (caseId: string, noteText: string, createdBy: string) => {
  return fetchWithAuth(`/orchestrator/cases/${caseId}/notes`, {
    method: 'POST',
    body: JSON.stringify({ note_text: noteText, created_by: createdBy }),
  });
};

export const resolveCase = async (caseId: string, data: any) => {
  return fetchWithAuth(`/orchestrator/cases/${caseId}/resolve`, {
    method: 'POST',
    body: JSON.stringify(data),
  });
};

export const closeCase = async (caseId: string, closedBy: string) => {
  return fetchWithAuth(`/orchestrator/cases/${caseId}/close?closed_by=${closedBy}`, {
    method: 'PATCH',
  });
};

export const getCaseTimeline = async (caseId: string) => {
  return fetchWithAuth(`/orchestrator/cases/${caseId}/timeline`);
};

export const getCaseNotes = async (caseId: string) => {
  return fetchWithAuth(`/orchestrator/cases/${caseId}/notes`);
};

// Watchlist
export const getWatchlists = async (params?: Record<string, any>) => {
  const query = params ? '?' + new URLSearchParams(params).toString() : '';
  return fetchWithAuth(`/orchestrator/watchlists${query}`);
};

export const createWatchlistEntry = async (data: any) => {
  return fetchWithAuth('/orchestrator/watchlists', {
    method: 'POST',
    body: JSON.stringify(data),
  });
};

export const updateWatchlistEntry = async (watchlistId: string, data: any) => {
  return fetchWithAuth(`/orchestrator/watchlists/${watchlistId}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  });
};

export const deleteWatchlistEntry = async (watchlistId: string) => {
  return fetchWithAuth(`/orchestrator/watchlists/${watchlistId}`, {
    method: 'DELETE',
  });
};

export const checkWatchlist = async (entityType: string, entityValue: string) => {
  return fetchWithAuth('/orchestrator/watchlists/check', {
    method: 'POST',
    body: JSON.stringify({ entity_type: entityType, entity_value: entityValue }),
  });
};

export const bulkImportWatchlist = async (entries: any[]) => {
  return fetchWithAuth('/orchestrator/watchlists/bulk/import', {
    method: 'POST',
    body: JSON.stringify({ entries }),
  });
};

// Investigation
export const getCustomer360 = async (customerId: string) => {
  return fetchWithAuth(`/orchestrator/investigation/customer/${customerId}`);
};

export const getCustomerTimeline = async (customerId: string) => {
  return fetchWithAuth(`/orchestrator/investigation/customer/${customerId}/timeline`);
};

// Metrics
export const getAlertMetrics = async (days: number = 7) => {
  return fetchWithAuth(`/orchestrator/metrics/alerts?days=${days}`);
};

export const getCaseMetrics = async (days: number = 7) => {
  return fetchWithAuth(`/orchestrator/metrics/cases?days=${days}`);
};

export const getDispositionSummary = async (days: number = 30) => {
  return fetchWithAuth(`/orchestrator/metrics/disposition-summary?days=${days}`);
};

export const getTopRules = async (days: number = 7, limit: number = 10) => {
  return fetchWithAuth(`/orchestrator/metrics/top-rules?days=${days}&limit=${limit}`);
};

// Users
export const getUsers = async () => {
  return fetchWithAuth('/orchestrator/users');
};

export const createUser = async (data: any) => {
  return fetchWithAuth('/orchestrator/users/register', {
    method: 'POST',
    body: JSON.stringify(data),
  });
};

export const updateUser = async (userId: string, data: any) => {
  return fetchWithAuth(`/orchestrator/users/${userId}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  });
};

// Dispositions
export const createDisposition = async (data: any) => {
  return fetchWithAuth('/orchestrator/dispositions', {
    method: 'POST',
    body: JSON.stringify(data),
  });
};

// ML - Machine Learning endpoints
export const uploadMLData = async (file: File) => {
  const formData = new FormData();
  formData.append('file', file);

  const headers: HeadersInit = {};
  if (authToken) {
    headers['Authorization'] = `Bearer ${authToken}`;
  }

  const response = await fetch(`${API_GATEWAY_URL}/api/orchestrator/ml/upload-data`, {
    method: 'POST',
    headers,
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({
      status: 'error',
      message: 'Upload failed',
    }));
    throw new Error(error.message || error.detail || 'Upload failed');
  }

  return response.json();
};

export const trainMLModel = async (modelName: string, imbalanceMethod: string = 'smote') => {
  return fetchWithAuth(`/orchestrator/ml/train-model?model_name=${modelName}&imbalance_method=${imbalanceMethod}`, {
    method: 'POST',
  });
};

// Chatbot API
export const chatWithBot = async (data: {
  messages: Array<{ role: 'user' | 'assistant'; content: string }>;
  task_type: 'sql_template' | 'feature_mapping' | 'rule_json';
  context?: string;
}) => {
  return fetchWithAuth('/orchestrator/chatbot/chat', {
    method: 'POST',
    body: JSON.stringify(data),
  });
};

export const compareMLModels = async (data: {
  models: string[];
  imbalance_methods: string[];
  test_size?: number;
}) => {
  return fetchWithAuth('/orchestrator/ml/compare-models', {
    method: 'POST',
    body: JSON.stringify(data),
  });
};

export const predictFraud = async (data: {
  transaction: Record<string, number>;
  model_name?: string;
  imbalance_method?: string;
}) => {
  return fetchWithAuth('/orchestrator/ml/predict', {
    method: 'POST',
    body: JSON.stringify(data),
  });
};

export const getAvailableMLModels = async () => {
  return fetchWithAuth('/orchestrator/ml/models');
};

export const getMLHealth = async () => {
  return fetchWithAuth('/orchestrator/ml/health');
};
