const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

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

const fetchWithAuth = async (url: string, options: RequestInit = {}) => {
  const headers: HeadersInit = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };

  if (authToken) {
    headers['X-API-Key'] = authToken;
  }

  const response = await fetch(`${API_BASE_URL}${url}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Request failed' }));
    throw new Error(error.detail || 'Request failed');
  }

  return response.json();
};

// Auth
export const login = async (username: string, password: string) => {
  return fetchWithAuth('/users/login', {
    method: 'POST',
    body: JSON.stringify({ username, password }),
  });
};

export const register = async (data: {
  username: string;
  email: string;
  full_name: string;
  password: string;
  role: string;
  team: string;
}) => {
  return fetchWithAuth('/users/register', {
    method: 'POST',
    body: JSON.stringify(data),
  });
};

// Dashboard
export const getDashboardSummary = async () => {
  return fetchWithAuth('/metrics/summary');
};

// Providers
export const getProviders = async () => {
  return fetchWithAuth('/providers');
};

export const createProvider = async (data: any) => {
  return fetchWithAuth('/providers', {
    method: 'POST',
    body: JSON.stringify(data),
  });
};

export const updateProvider = async (name: string, data: any) => {
  return fetchWithAuth(`/providers/${name}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  });
};

export const deleteProvider = async (name: string) => {
  return fetchWithAuth(`/providers/${name}`, {
    method: 'DELETE',
  });
};

export const toggleProvider = async (name: string) => {
  return fetchWithAuth(`/providers/${name}/toggle`, {
    method: 'PATCH',
  });
};

export const testDatabaseConnection = async (name: string) => {
  return fetchWithAuth(`/providers/${name}/test-connection`, {
    method: 'POST',
  });
};

// Rules
export const getRules = async () => {
  return fetchWithAuth('/rules');
};

export const createRule = async (data: any) => {
  return fetchWithAuth('/rules', {
    method: 'POST',
    body: JSON.stringify(data),
  });
};

export const publishRule = async (ruleId: string) => {
  return fetchWithAuth(`/rules/${ruleId}/publish`, {
    method: 'POST',
  });
};

export const evaluateRule = async (ruleId: string, data: any) => {
  return fetchWithAuth(`/rules/${ruleId}/evaluate`, {
    method: 'POST',
    body: JSON.stringify(data),
  });
};

export const deleteRule = async (ruleId: string) => {
  return fetchWithAuth(`/rules/${ruleId}`, {
    method: 'DELETE',
  });
};

// Alerts
export const getAlerts = async (params?: Record<string, any>) => {
  const query = params ? '?' + new URLSearchParams(params).toString() : '';
  return fetchWithAuth(`/alerts${query}`);
};

export const createAlert = async (data: any) => {
  return fetchWithAuth('/alerts', {
    method: 'POST',
    body: JSON.stringify(data),
  });
};

export const assignAlert = async (alertId: string, assignedTo: string) => {
  return fetchWithAuth(`/alerts/${alertId}/assign`, {
    method: 'POST',
    body: JSON.stringify({ assigned_to: assignedTo }),
  });
};

export const addAlertNote = async (alertId: string, noteText: string, createdBy: string) => {
  return fetchWithAuth(`/alerts/${alertId}/notes`, {
    method: 'POST',
    body: JSON.stringify({ note_text: noteText, note_type: 'comment', created_by: createdBy }),
  });
};

export const closeAlert = async (alertId: string) => {
  return fetchWithAuth(`/alerts/${alertId}/close`, {
    method: 'PATCH',
  });
};

// Cases
export const getCases = async (params?: Record<string, any>) => {
  const query = params ? '?' + new URLSearchParams(params).toString() : '';
  return fetchWithAuth(`/cases${query}`);
};

export const getCase = async (caseId: string) => {
  return fetchWithAuth(`/cases/${caseId}`);
};

export const createCase = async (data: any) => {
  return fetchWithAuth('/cases', {
    method: 'POST',
    body: JSON.stringify(data),
  });
};

export const updateCase = async (caseId: string, data: any, updatedBy: string) => {
  return fetchWithAuth(`/cases/${caseId}?updated_by=${updatedBy}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  });
};

export const assignCase = async (caseId: string, assignedTo: string, assignedBy: string) => {
  return fetchWithAuth(`/cases/${caseId}/assign`, {
    method: 'POST',
    body: JSON.stringify({ assigned_to: assignedTo, assigned_by: assignedBy }),
  });
};

export const addCaseNote = async (caseId: string, noteText: string, createdBy: string) => {
  return fetchWithAuth(`/cases/${caseId}/notes`, {
    method: 'POST',
    body: JSON.stringify({ note_text: noteText, created_by: createdBy }),
  });
};

export const resolveCase = async (caseId: string, data: any) => {
  return fetchWithAuth(`/cases/${caseId}/resolve`, {
    method: 'POST',
    body: JSON.stringify(data),
  });
};

export const closeCase = async (caseId: string, closedBy: string) => {
  return fetchWithAuth(`/cases/${caseId}/close?closed_by=${closedBy}`, {
    method: 'PATCH',
  });
};

export const getCaseTimeline = async (caseId: string) => {
  return fetchWithAuth(`/cases/${caseId}/timeline`);
};

export const getCaseNotes = async (caseId: string) => {
  return fetchWithAuth(`/cases/${caseId}/notes`);
};

// Watchlist
export const getWatchlists = async (params?: Record<string, any>) => {
  const query = params ? '?' + new URLSearchParams(params).toString() : '';
  return fetchWithAuth(`/watchlists${query}`);
};

export const createWatchlistEntry = async (data: any) => {
  return fetchWithAuth('/watchlists', {
    method: 'POST',
    body: JSON.stringify(data),
  });
};

export const updateWatchlistEntry = async (watchlistId: string, data: any) => {
  return fetchWithAuth(`/watchlists/${watchlistId}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  });
};

export const deleteWatchlistEntry = async (watchlistId: string) => {
  return fetchWithAuth(`/watchlists/${watchlistId}`, {
    method: 'DELETE',
  });
};

export const checkWatchlist = async (entityType: string, entityValue: string) => {
  return fetchWithAuth('/watchlists/check', {
    method: 'POST',
    body: JSON.stringify({ entity_type: entityType, entity_value: entityValue }),
  });
};

export const bulkImportWatchlist = async (entries: any[]) => {
  return fetchWithAuth('/watchlists/bulk/import', {
    method: 'POST',
    body: JSON.stringify({ entries }),
  });
};

// Investigation
export const getCustomer360 = async (customerId: string) => {
  return fetchWithAuth(`/investigation/customer/${customerId}`);
};

export const getCustomerTimeline = async (customerId: string) => {
  return fetchWithAuth(`/investigation/customer/${customerId}/timeline`);
};

// Metrics
export const getAlertMetrics = async (days: number = 7) => {
  return fetchWithAuth(`/metrics/alerts?days=${days}`);
};

export const getCaseMetrics = async (days: number = 7) => {
  return fetchWithAuth(`/metrics/cases?days=${days}`);
};

export const getDispositionSummary = async (days: number = 30) => {
  return fetchWithAuth(`/metrics/disposition-summary?days=${days}`);
};

export const getTopRules = async (days: number = 7, limit: number = 10) => {
  return fetchWithAuth(`/metrics/top-rules?days=${days}&limit=${limit}`);
};

// Users
export const getUsers = async () => {
  return fetchWithAuth('/users');
};

export const createUser = async (data: any) => {
  return fetchWithAuth('/users/register', {
    method: 'POST',
    body: JSON.stringify(data),
  });
};

export const updateUser = async (userId: string, data: any) => {
  return fetchWithAuth(`/users/${userId}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  });
};

// Dispositions
export const createDisposition = async (data: any) => {
  return fetchWithAuth('/dispositions', {
    method: 'POST',
    body: JSON.stringify(data),
  });
};
