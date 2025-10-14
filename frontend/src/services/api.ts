import axios, { AxiosInstance, AxiosResponse } from 'axios';
import { io, Socket } from 'socket.io-client';

// Types
export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
  metadata?: {
    confidence?: number;
    sources?: Source[];
    hallucination_score?: number;
    evaluation_metrics?: EvaluationMetrics;
  };
}

export interface Source {
  document_id: string;
  title: string;
  content: string;
  page?: number;
  relevance_score: number;
  url?: string;
}

export interface EvaluationMetrics {
  faithfulness: number;
  answer_relevancy: number;
  context_precision: number;
  context_recall: number;
  hallucination_rate: number;
  response_quality: number;
  semantic_similarity: number;
  overall_score: number;
  grade: string;
}

export interface Conversation {
  id: string;
  assistant_type: string;
  title: string;
  created_at: string;
  updated_at: string;
  message_count: number;
}

export interface Assistant {
  id: string;
  name: string;
  type: string;
  description: string;
  system_prompt: string;
  prompt_template: string;
  config: Record<string, any>;
  capabilities: string[];
  example_queries: string[];
}

export interface Document {
  id: string;
  filename: string;
  title: string;
  content_type: string;
  file_size: number;
  upload_date: string;
  processed: boolean;
  chunk_count: number;
  metadata: Record<string, any>;
}

export interface Evaluation {
  id: string;
  type: string;
  assistant_type: string;
  test_case_count: number;
  avg_score: number;
  grade: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
  created_at: string;
  completed_at?: string;
  metrics: EvaluationMetrics;
  details: any[];
}

export interface SystemMetrics {
  total_conversations: number;
  total_messages: number;
  total_documents: number;
  total_evaluations: number;
  avg_response_time: number;
  avg_confidence: number;
  system_health: 'healthy' | 'warning' | 'error';
  system_status: 'healthy' | 'warning' | 'error';
  active_users: number;
  api_calls_today: number;
  api_calls_rate: number;
  cpu_usage: number;
  memory_usage: number;
  disk_used: number;
  disk_total: number;
  services: Record<string, 'running' | 'stopped' | 'error'>;
}

class ApiService {
  private api: AxiosInstance;
  private socket: Socket | null = null;

  constructor() {
    this.api = axios.create({
      baseURL: process.env.REACT_APP_API_URL || 'http://localhost:8001',
      timeout: 30000,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    // Request interceptor
    this.api.interceptors.request.use(
      (config) => {
        // Add auth token if available
        const token = localStorage.getItem('auth_token');
        if (token) {
          config.headers.Authorization = `Bearer ${token}`;
        }
        return config;
      },
      (error) => Promise.reject(error)
    );

    // Response interceptor
    this.api.interceptors.response.use(
      (response) => response,
      (error) => {
        if (error.response?.status === 401) {
          // Handle unauthorized
          localStorage.removeItem('auth_token');
          window.location.href = '/login';
        }
        return Promise.reject(error);
      }
    );
  }

  // Socket connection
  connectSocket(): Socket {
    if (!this.socket) {
      this.socket = io(process.env.REACT_APP_API_URL || 'http://localhost:8001');
    }
    return this.socket;
  }

  disconnectSocket(): void {
    if (this.socket) {
      this.socket.disconnect();
      this.socket = null;
    }
  }

  // Chat API
  async sendMessage(
    message: string,
    assistantType: string,
    conversationId?: string
  ): Promise<AxiosResponse<{ conversation_id: string; message: Message }>> {
    return this.api.post('/api/chat/message', {
      message,
      assistant_type: assistantType,
      conversation_id: conversationId,
    });
  }

  async getConversations(assistantType?: string): Promise<AxiosResponse<Conversation[]>> {
    const params = assistantType ? { assistant_type: assistantType } : {};
    return this.api.get('/api/chat/conversations', { params });
  }

  async getConversationHistory(conversationId: string): Promise<AxiosResponse<Message[]>> {
    return this.api.get(`/api/chat/conversations/${conversationId}/messages`);
  }

  async deleteConversation(conversationId: string): Promise<AxiosResponse<void>> {
    return this.api.delete(`/api/chat/conversations/${conversationId}`);
  }

  // Assistants API
  async getAssistants(): Promise<AxiosResponse<Assistant[]>> {
    return this.api.get('/api/assistants');
  }

  async getAssistant(assistantType: string): Promise<AxiosResponse<Assistant>> {
    return this.api.get(`/api/assistants/${assistantType}`);
  }

  async updateAssistantConfig(
    assistantType: string,
    config: Partial<Assistant>
  ): Promise<AxiosResponse<Assistant>> {
    return this.api.put(`/api/assistants/${assistantType}/config`, config);
  }

  async getAssistantCapabilities(assistantType: string): Promise<AxiosResponse<{
    capabilities: string[];
    example_queries: string[];
    specialties?: string[];
    frameworks?: string[];
  }>> {
    return this.api.get(`/api/assistants/${assistantType}/capabilities`);
  }

  // Documents API
  async uploadDocument(file: File, assistantType?: string): Promise<AxiosResponse<Document>> {
    const formData = new FormData();
    formData.append('file', file);
    if (assistantType) {
      formData.append('assistant_type', assistantType);
    }

    return this.api.post('/api/documents/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
  }

  async getDocuments(assistantType?: string): Promise<AxiosResponse<Document[]>> {
    const params = assistantType ? { assistant_type: assistantType } : {};
    return this.api.get('/api/documents', { params });
  }

  async getDocument(documentId: string): Promise<AxiosResponse<Document>> {
    return this.api.get(`/api/documents/${documentId}`);
  }

  async deleteDocument(documentId: string): Promise<AxiosResponse<void>> {
    return this.api.delete(`/api/documents/${documentId}`);
  }

  async reprocessDocument(documentId: string): Promise<AxiosResponse<Document>> {
    return this.api.post(`/api/documents/${documentId}/reprocess`);
  }

  async getDocumentStats(): Promise<AxiosResponse<{
    total_documents: number;
    total_size: number;
    by_type: Record<string, number>;
    by_assistant: Record<string, number>;
  }>> {
    return this.api.get('/api/documents/stats');
  }

  // Evaluation API
  async runEvaluation(config: {
    type: string;
    assistant_type: string;
    test_cases: number;
  }): Promise<AxiosResponse<Evaluation>> {
    return this.api.post('/api/evaluation/run', {
      type: config.type,
      assistant_type: config.assistant_type,
      test_cases: config.test_cases,
    });
  }

  async getEvaluations(assistantType?: string): Promise<AxiosResponse<Evaluation[]>> {
    const params = assistantType ? { assistant_type: assistantType } : {};
    return this.api.get('/api/evaluation/evaluations', { params });
  }

  async getEvaluation(evaluationId: string): Promise<AxiosResponse<Evaluation>> {
    return this.api.get(`/api/evaluation/evaluations/${evaluationId}`);
  }

  async getEvaluationSummary(): Promise<AxiosResponse<{
    total_evaluations: number;
    avg_score: number;
    by_assistant: Record<string, { count: number; avg_score: number; grade: string }>;
    recent_evaluations: Evaluation[];
  }>> {
    return this.api.get('/api/evaluation/summary');
  }

  async runBenchmark(
    assistantType: string,
    benchmarkName: string
  ): Promise<AxiosResponse<Evaluation>> {
    return this.api.post('/api/evaluation/benchmark', {
      assistant_type: assistantType,
      benchmark_name: benchmarkName,
    });
  }

  async getBenchmarks(assistantType?: string): Promise<AxiosResponse<{
    benchmarks: Array<{
      name: string;
      description: string;
      test_count: number;
      assistant_types: string[];
    }>;
  }>> {
    const params = assistantType ? { assistant_type: assistantType } : {};
    return this.api.get('/api/evaluation/benchmarks', { params });
  }

  // Metrics API
  async getSystemMetrics(): Promise<AxiosResponse<SystemMetrics>> {
    return this.api.get('/api/metrics/system');
  }

  async getAssistantMetrics(assistantType: string): Promise<AxiosResponse<{
    total_conversations: number;
    total_messages: number;
    avg_response_time: number;
    avg_confidence: number;
    usage_trend: Array<{ date: string; count: number }>;
  }>> {
    return this.api.get(`/api/metrics/assistant/${assistantType}`);
  }

  async getUsageMetrics(days: number = 30): Promise<AxiosResponse<{
    daily_usage: Array<{ date: string; conversations: number; messages: number }>;
    assistant_usage: Record<string, number>;
    peak_hours: Array<{ hour: number; count: number }>;
  }>> {
    return this.api.get('/api/metrics/usage', { params: { days } });
  }

  async getPerformanceMetrics(): Promise<AxiosResponse<{
    avg_response_time: number;
    avg_confidence: number;
    hallucination_rate: number;
    response_time_trend: Array<{ date: string; avg_time: number }>;
    confidence_distribution: Array<{ range: string; count: number }>;
  }>> {
    return this.api.get('/api/metrics/performance');
  }

  // Admin API
  async getSystemStatus(): Promise<AxiosResponse<{
    status: 'healthy' | 'warning' | 'error';
    services: Record<string, { status: string; last_check: string }>;
    version: string;
    uptime: number;
  }>> {
    return this.api.get('/api/admin/status');
  }

  async cleanupData(options: {
    older_than_days: number;
    cleanup_conversations?: boolean;
    cleanup_evaluations?: boolean;
    cleanup_documents?: boolean;
  }): Promise<AxiosResponse<{
    conversations_deleted: number;
    evaluations_deleted: number;
    documents_deleted: number;
  }>> {
    return this.api.post('/api/admin/cleanup', options);
  }

  async createBackup(): Promise<AxiosResponse<{ backup_id: string; filename: string }>> {
    return this.api.post('/api/admin/backup');
  }

  async getBackups(): Promise<AxiosResponse<Array<{
    id: string;
    filename: string;
    created_at: string;
    size: number;
  }>>> {
    return this.api.get('/api/admin/backups');
  }

  async updateSystemConfig(config: Record<string, any>): Promise<AxiosResponse<void>> {
    return this.api.put('/api/admin/config', config);
  }

  async reindexVectorStore(): Promise<AxiosResponse<{ status: string; documents_reindexed: number }>> {
    return this.api.post('/api/admin/reindex');
  }

  async getSystemLogs(level?: string, limit?: number): Promise<AxiosResponse<Array<{
    timestamp: string;
    level: string;
    message: string;
    module: string;
  }>>> {
    const params: any = {};
    if (level) params.level = level;
    if (limit) params.limit = limit;
    return this.api.get('/api/admin/logs', { params });
  }

  // User Settings API
  async getUserSettings(): Promise<AxiosResponse<Record<string, any>>> {
    return this.api.get('/api/user/settings');
  }

  async updateUserSettings(settings: Record<string, any>): Promise<AxiosResponse<void>> {
    return this.api.put('/api/user/settings', settings);
  }

  async resetUserSettings(): Promise<AxiosResponse<void>> {
    return this.api.post('/api/user/settings/reset');
  }

  // Feedback API
  async submitFeedback(
    messageId: string,
    rating: number,
    feedback?: string
  ): Promise<AxiosResponse<void>> {
    return this.api.post('/api/feedback', {
      message_id: messageId,
      rating,
      feedback,
    });
  }

  // Missing Admin API methods
  async getSystemSettings(): Promise<AxiosResponse<Record<string, any>>> {
    return this.api.get('/api/admin/settings');
  }

  async updateSystemSettings(settings: Record<string, any>): Promise<AxiosResponse<void>> {
    return this.api.put('/api/admin/settings', settings);
  }

  async getUsers(): Promise<AxiosResponse<Array<{
    id: string;
    username: string;
    email: string;
    role: string;
    created_at: string;
    last_login?: string;
  }>>> {
    return this.api.get('/api/admin/users');
  }

  async getUsageAnalytics(): Promise<AxiosResponse<{
    total_users: number;
    active_users: number;
    total_conversations: number;
    total_messages: number;
    usage_by_assistant: Record<string, number>;
    daily_usage: Array<{ date: string; active_users: number; conversations: number; api_calls: number }>;
  }>> {
    return this.api.get('/api/admin/analytics');
  }

  // Missing Evaluation API methods
  async getEvaluationMetrics(): Promise<AxiosResponse<{
    total_evaluations: number;
    avg_score: number;
    pass_rate: number;
    by_assistant: Record<string, { count: number; avg_score: number; pass_rate: number }>;
    by_metric: Record<string, { avg_score: number; distribution: Record<string, number> }>;
  }>> {
    return this.api.get('/api/evaluation/metrics');
  }

  async getEvaluationTrends(): Promise<AxiosResponse<{
    score_trend: Array<{ date: string; avg_score: number }>;
    volume_trend: Array<{ date: string; count: number }>;
    assistant_trends: Record<string, Array<{ date: string; avg_score: number }>>;
  }>> {
    return this.api.get('/api/evaluation/trends');
  }

  async runAbTest(config: {
    name: string;
    description: string;
    assistant_a: string;
    assistant_b: string;
    test_cases: any[];
  }): Promise<AxiosResponse<{
    test_id: string;
    status: string;
    results?: {
      assistant_a_score: number;
      assistant_b_score: number;
      winner: string;
      confidence: number;
    };
  }>> {
    return this.api.post('/api/evaluation/ab-test', config);
  }
}

export const apiService = new ApiService();
export default apiService;