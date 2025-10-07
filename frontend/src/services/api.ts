import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000, // 30 second timeout
});

// Add request interceptor for logging
api.interceptors.request.use(
  (config) => {
    console.log(`Making API request: ${config.method?.toUpperCase()} ${config.url}`);
    return config;
  },
  (error) => {
    console.error('API request error:', error);
    return Promise.reject(error);
  }
);

// Add response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 413) {
      throw new Error('File too large. Maximum size is 10MB.');
    } else if (error.response?.status === 429) {
      throw new Error('Rate limit exceeded. Please try again later.');
    } else if (error.response?.status >= 500) {
      throw new Error('Server error. Please try again later.');
    }
    throw error;
  }
);

// ============================================================================
// TYPE DEFINITIONS
// ============================================================================

export interface AutomationRequest {
  prompt: string;
  task_type?: string;
  include_screenshot?: boolean;
}

export interface EnhancedAutomationRequest {
  prompt: string;
  task_type?: 'automation' | 'extraction' | 'research' | 'ecommerce' | 'social';
  output_format?: 'general' | 'products' | 'news' | 'structured';
  include_screenshot?: boolean;
  custom_config?: Record<string, any>;
  max_steps?: number;
  require_validation?: boolean;
}

export interface StructuredAutomationRequest {
  prompt: string;
  output_schema: Record<string, any>;
  task_type?: string;
  include_screenshot?: boolean;
  max_steps?: number;
}

export interface QuickAutomationRequest {
  prompt: string;
  task_type?: string;
  priority?: 'low' | 'normal' | 'high';
}

export interface BulkAutomationRequest {
  tasks: Array<{
    prompt: string;
    task_type?: string;
    output_format?: string;
    custom_config?: Record<string, any>;
  }>;
  concurrent_limit?: number;
  task_type?: string;
}

export interface TaskStatus {
  task_id: string;
  status: string;
  progress: number;
  current_step?: string;
  error?: string;
  estimated_remaining?: string;
}

export interface AutomationResult {
  task_id: string;
  status: string;
  result?: Record<string, any>;
  execution_time?: number;
  task_type?: string;
  output_format?: string;
  success?: boolean;
  metadata?: {
    screenshots: string[];
    urls_visited: string[];
    actions_taken: number;
    files_created: string[];
  };
  performance?: {
    execution_time: number;
    steps_completed: number;
    success_rate: number;
  };
}

export interface VoiceTranscriptionResult {
  transcription: string;
  file_name?: string;
  file_size?: number;
  processing_time?: string;
}

export interface TemplateData {
  task_types: Record<string, {
    description: string;
    examples: string[];
    output_formats: string[];
  }>;
  output_formats: Record<string, {
    description: string;
    schema?: Record<string, string>;
    use_case?: string;
  }>;
  sample_prompts: Record<string, string>;
  best_practices: {
    prompts: string[];
    task_types: string[];
  };
}

export interface SystemCapabilities {
  limits: {
    max_steps_per_task: number;
    max_concurrent_tasks: number;
    max_file_size_mb: number;
    supported_file_types: string[];
    session_timeout_minutes: number;
  };
  features: {
    voice_transcription: boolean;
    ai_processing: boolean;
    screenshot_capture: boolean;
    file_upload: boolean;
    structured_output: boolean;
    custom_actions: boolean;
    bulk_processing: boolean;
  };
  browser_support: {
    chromium: boolean;
    headless_mode: boolean;
    extensions: boolean;
    mobile_emulation: boolean;
    javascript: boolean;
  };
}

export interface AnalyticsSummary {
  total_tasks: number;
  completed_tasks: number;
  failed_tasks: number;
  success_rate: number;
  average_execution_time: number;
  most_common_task_type: string;
  task_type_distribution: Record<string, number>;
  performance_trends: {
    last_24h: number;
    last_7d: number;
  };
}

// ============================================================================
// BASIC AUTOMATION API
// ============================================================================

export const automationAPI = {
  async executeAutomation(request: AutomationRequest) {
    const response = await api.post('/automation/execute', request);
    return response.data;
  },

  async quickAutomation(request: QuickAutomationRequest) {
    const response = await api.post('/automation/quick', request);
    return response.data;
  },

  async getTaskStatus(taskId: string): Promise<TaskStatus> {
    const response = await api.get(`/automation/status/${taskId}`);
    return response.data;
  },

  async getTaskResult(taskId: string): Promise<AutomationResult> {
    const response = await api.get(`/automation/result/${taskId}`);
    return response.data;
  },

  async listTasks() {
    const response = await api.get('/automation/tasks');
    return response.data;
  }
};

// ============================================================================
// ENHANCED AUTOMATION API
// ============================================================================

export const enhancedAutomationAPI = {
  async executeEnhanced(request: EnhancedAutomationRequest) {
    const response = await api.post('/automation/enhanced', request);
    return response.data;
  },

  async executeStructured(request: StructuredAutomationRequest) {
    const response = await api.post('/automation/structured', request);
    return response.data;
  },

  async executeBulk(request: BulkAutomationRequest) {
    const response = await api.post('/automation/bulk', request);
    return response.data;
  },

  async getTemplates(): Promise<TemplateData> {
    const response = await api.get('/automation/templates');
    return response.data;
  },

  async getCapabilities(): Promise<SystemCapabilities> {
    const response = await api.get('/automation/capabilities');
    return response.data;
  }
};

// ============================================================================
// VOICE API
// ============================================================================

export const voiceAPI = {
  async transcribeVoice(audioBlob: Blob): Promise<VoiceTranscriptionResult> {
    const formData = new FormData();
    formData.append('audio_file', audioBlob, 'audio.wav');
    
    const response = await api.post('/voice/transcribe', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  async transcribeAndExecute(
    audioBlob: Blob, 
    taskType: string = 'automation'
  ) {
    const formData = new FormData();
    formData.append('audio_file', audioBlob, 'audio.wav');
    
    const response = await api.post('/voice/transcribe-and-execute', formData, {
      params: { task_type: taskType },
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  }
};

// ============================================================================
// ANALYTICS API
// ============================================================================

export const analyticsAPI = {
  async getSummary(): Promise<AnalyticsSummary> {
    const response = await api.get('/analytics/summary');
    return response.data;
  }
};

// ============================================================================
// UTILITY FUNCTIONS
// ============================================================================

export const utilityAPI = {
  async healthCheck() {
    const response = await api.get('/health');
    return response.data;
  },

  async getSystemStatus() {
    const response = await api.get('/');
    return response.data;
  }
};

// ============================================================================
// POLLING UTILITIES
// ============================================================================

export class TaskMonitor {
  private pollInterval: number;
  private maxPolls: number;

  constructor(pollInterval: number = 2000, maxPolls: number = 150) {
    this.pollInterval = pollInterval;
    this.maxPolls = maxPolls;
  }

  async pollTaskStatus(
    taskId: string, 
    onUpdate?: (status: TaskStatus) => void,
    onComplete?: (result: AutomationResult) => void,
    onError?: (error: string) => void
  ): Promise<AutomationResult> {
    let pollCount = 0;

    return new Promise((resolve, reject) => {
      const poll = async () => {
        try {
          pollCount++;
          
          if (pollCount > this.maxPolls) {
            reject(new Error('Task monitoring timeout'));
            return;
          }

          const status = await automationAPI.getTaskStatus(taskId);
          onUpdate?.(status);

          if (status.status === 'completed' || status.status === 'failed') {
            try {
              const result = await automationAPI.getTaskResult(taskId);
              if (status.status === 'completed') {
                onComplete?.(result);
                resolve(result);
              } else {
                onError?.(status.error || 'Task failed');
                reject(new Error(status.error || 'Task failed'));
              }
            } catch (resultError) {
              onError?.('Failed to get task result');
              reject(resultError);
            }
          } else {
            // Continue polling
            setTimeout(poll, this.pollInterval);
          }
        } catch (error) {
          onError?.('Failed to check task status');
          reject(error);
        }
      };

      poll();
    });
  }

  async pollMultipleTasks(
    taskIds: string[],
    onTaskUpdate?: (taskId: string, status: TaskStatus) => void,
    onTaskComplete?: (taskId: string, result: AutomationResult) => void,
    onAllComplete?: (results: Record<string, AutomationResult>) => void
  ): Promise<Record<string, AutomationResult>> {
    const results: Record<string, AutomationResult> = {};
    const promises = taskIds.map(taskId => 
      this.pollTaskStatus(
        taskId,
        (status) => onTaskUpdate?.(taskId, status),
        (result) => {
          results[taskId] = result;
          onTaskComplete?.(taskId, result);
        }
      )
    );

    try {
      await Promise.all(promises);
      onAllComplete?.(results);
      return results;
    } catch (error) {
      throw error;
    }
  }
}

// ============================================================================
// PRESET CONFIGURATIONS
// ============================================================================

export const presetConfigs = {
  // Fast execution for simple tasks
  quickTask: {
    max_steps: 10,
    custom_config: {
      headless: true,
      timeout: 30000
    }
  },

  // Detailed extraction with validation
  detailedExtraction: {
    max_steps: 30,
    require_validation: true,
    include_screenshot: true,
    custom_config: {
      headless: false,
      timeout: 60000
    }
  },

  // E-commerce focused configuration
  ecommerce: {
    task_type: 'ecommerce' as const,
    output_format: 'products' as const,
    max_steps: 25,
    include_screenshot: true
  },

  // Research and news gathering
  research: {
    task_type: 'research' as const,
    output_format: 'news' as const,
    max_steps: 20,
    require_validation: true
  },

  // Bulk processing optimized
  bulkProcessing: {
    concurrent_limit: 3,
    custom_config: {
      headless: true,
      timeout: 45000
    }
  }
};

// ============================================================================
// HELPER FUNCTIONS
// ============================================================================

export const helpers = {
  // Create a task with preset configuration
  createPresetTask(prompt: string, preset: keyof typeof presetConfigs): EnhancedAutomationRequest {
    return {
      prompt,
      ...presetConfigs[preset]
    };
  },

  // Validate task prompt
  validatePrompt(prompt: string): { valid: boolean; message?: string } {
    if (!prompt.trim()) {
      return { valid: false, message: 'Prompt cannot be empty' };
    }
    if (prompt.length < 10) {
      return { valid: false, message: 'Prompt should be at least 10 characters long' };
    }
    if (prompt.length > 1000) {
      return { valid: false, message: 'Prompt should be less than 1000 characters' };
    }
    return { valid: true };
  },

  // Format execution time
  formatExecutionTime(seconds: number): string {
    if (seconds < 60) {
      return `${seconds.toFixed(1)}s`;
    } else if (seconds < 3600) {
      return `${Math.floor(seconds / 60)}m ${(seconds % 60).toFixed(0)}s`;
    } else {
      return `${Math.floor(seconds / 3600)}h ${Math.floor((seconds % 3600) / 60)}m`;
    }
  },

  // Generate task summary
  generateTaskSummary(result: AutomationResult): string {
    const { task_type, execution_time, metadata } = result;
    const actions = metadata?.actions_taken || 0;
    const urls = metadata?.urls_visited?.length || 0;
    const time = execution_time ? this.formatExecutionTime(execution_time) : 'Unknown';
    
    return `${task_type} task completed in ${time}. Performed ${actions} actions across ${urls} pages.`;
  }
};

// Default export
export default api;
