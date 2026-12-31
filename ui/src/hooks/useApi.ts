import { useCallback } from 'react';
import axios, { AxiosError } from 'axios';
import { useStore } from '@store/useStore';
import type {
  HealthStatus,
  VideoItem,
  JobItem,
  ClipCandidate,
  Clip,
  ExportRecord,
  Project,
  SettingsData,
  CreateJobPayload,
  GenerateClipsOptions,
} from '@types';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8765';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add request interceptor for auth if needed
apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    console.error('API Error:', error.response?.status, error.message);
    return Promise.reject(error);
  }
);

export function useApi() {
  const { addNotification } = useStore();

  const handleError = useCallback((error: unknown, defaultMessage: string) => {
    const message = error instanceof Error ? error.message : defaultMessage;
    addNotification({ type: 'error', message });
    throw error;
  }, [addNotification]);

  // Health
  const getHealth = useCallback(async (): Promise<HealthStatus> => {
    try {
      const response = await apiClient.get<HealthStatus>('/health');
      return response.data;
    } catch (error) {
      return handleError(error, 'Failed to check health');
    }
  }, [handleError]);

  // Videos
  const getVideos = useCallback(async (): Promise<VideoItem[]> => {
    try {
      const response = await apiClient.get<VideoItem[]>('/videos');
      return response.data;
    } catch (error) {
      return handleError(error, 'Failed to fetch videos');
    }
  }, [handleError]);

  const getVideo = useCallback(async (id: string): Promise<VideoItem> => {
    try {
      const response = await apiClient.get<VideoItem>(`/videos/${id}`);
      return response.data;
    } catch (error) {
      return handleError(error, 'Failed to fetch video');
    }
  }, [handleError]);

  const deleteVideo = useCallback(async (id: string): Promise<void> => {
    try {
      await apiClient.delete(`/videos/${id}`);
    } catch (error) {
      return handleError(error, 'Failed to delete video');
    }
  }, [handleError]);

  // Jobs
  const getJobs = useCallback(async (): Promise<JobItem[]> => {
    try {
      const response = await apiClient.get<JobItem[]>('/jobs');
      return response.data;
    } catch (error) {
      return handleError(error, 'Failed to fetch jobs');
    }
  }, [handleError]);

  const createJob = useCallback(async (payload: CreateJobPayload): Promise<JobItem> => {
    try {
      const response = await apiClient.post<JobItem>('/jobs', payload);
      return response.data;
    } catch (error) {
      return handleError(error, 'Failed to create job');
    }
  }, [handleError]);

  const cancelJob = useCallback(async (id: string): Promise<void> => {
    try {
      await apiClient.post(`/jobs/${id}/cancel`);
    } catch (error) {
      return handleError(error, 'Failed to cancel job');
    }
  }, [handleError]);

  const retryJob = useCallback(async (id: string): Promise<void> => {
    try {
      await apiClient.post(`/jobs/${id}/retry`);
    } catch (error) {
      return handleError(error, 'Failed to retry job');
    }
  }, [handleError]);

  // Clips
  const getClips = useCallback(async (videoId: string): Promise<ClipCandidate[]> => {
    try {
      const response = await apiClient.get<ClipCandidate[]>(`/videos/${videoId}/clips`);
      return response.data;
    } catch (error) {
      return handleError(error, 'Failed to fetch clips');
    }
  }, [handleError]);

  const generateClips = useCallback(async (videoId: string, options: GenerateClipsOptions): Promise<void> => {
    try {
      await apiClient.post(`/videos/${videoId}/generate-clips`, options);
    } catch (error) {
      return handleError(error, 'Failed to generate clips');
    }
  }, [handleError]);

  const getClipsForReview = useCallback(async (): Promise<Clip[]> => {
    try {
      const response = await apiClient.get<Clip[]>('/clips/review');
      return response.data;
    } catch (error) {
      return handleError(error, 'Failed to fetch clips for review');
    }
  }, [handleError]);

  const approveClip = useCallback(async (id: string): Promise<void> => {
    try {
      await apiClient.post(`/clips/${id}/approve`);
    } catch (error) {
      return handleError(error, 'Failed to approve clip');
    }
  }, [handleError]);

  const rejectClip = useCallback(async (id: string): Promise<void> => {
    try {
      await apiClient.post(`/clips/${id}/reject`);
    } catch (error) {
      return handleError(error, 'Failed to reject clip');
    }
  }, [handleError]);

  const updateClip = useCallback(async (id: string, data: Partial<Clip>): Promise<void> => {
    try {
      await apiClient.patch(`/clips/${id}`, data);
    } catch (error) {
      return handleError(error, 'Failed to update clip');
    }
  }, [handleError]);

  const renderClip = useCallback(async (id: string): Promise<void> => {
    try {
      await apiClient.post(`/clips/${id}/render`);
    } catch (error) {
      return handleError(error, 'Failed to render clip');
    }
  }, [handleError]);

  const deleteClip = useCallback(async (id: string): Promise<void> => {
    try {
      await apiClient.delete(`/clips/${id}`);
    } catch (error) {
      return handleError(error, 'Failed to delete clip');
    }
  }, [handleError]);

  // Exports
  const getExports = useCallback(async (): Promise<ExportRecord[]> => {
    try {
      const response = await apiClient.get<ExportRecord[]>('/exports');
      return response.data;
    } catch (error) {
      return handleError(error, 'Failed to fetch exports');
    }
  }, [handleError]);

  const deleteExport = useCallback(async (id: string): Promise<void> => {
    try {
      await apiClient.delete(`/exports/${id}`);
    } catch (error) {
      return handleError(error, 'Failed to delete export record');
    }
  }, [handleError]);

  const retryExport = useCallback(async (id: string): Promise<void> => {
    try {
      await apiClient.post(`/exports/${id}/retry`);
    } catch (error) {
      return handleError(error, 'Failed to retry export');
    }
  }, [handleError]);

  const openExportFolder = useCallback(async (filePath: string): Promise<void> => {
    try {
      await apiClient.post('/exports/open-folder', { path: filePath });
    } catch (error) {
      return handleError(error, 'Failed to open folder');
    }
  }, [handleError]);

  // Projects
  const getProjects = useCallback(async (): Promise<Project[]> => {
    try {
      const response = await apiClient.get<Project[]>('/projects');
      return response.data;
    } catch (error) {
      return handleError(error, 'Failed to fetch projects');
    }
  }, [handleError]);

  const createProject = useCallback(async (data: { name: string }): Promise<Project> => {
    try {
      const response = await apiClient.post<Project>('/projects', data);
      return response.data;
    } catch (error) {
      return handleError(error, 'Failed to create project');
    }
  }, [handleError]);

  const deleteProject = useCallback(async (id: string): Promise<void> => {
    try {
      await apiClient.delete(`/projects/${id}`);
    } catch (error) {
      return handleError(error, 'Failed to delete project');
    }
  }, [handleError]);

  // Settings
  const getSettings = useCallback(async (): Promise<SettingsData> => {
    try {
      const response = await apiClient.get<SettingsData>('/settings');
      return response.data;
    } catch (error) {
      return handleError(error, 'Failed to fetch settings');
    }
  }, [handleError]);

  const updateSettings = useCallback(async (settings: SettingsData): Promise<void> => {
    try {
      await apiClient.patch('/settings', settings);
    } catch (error) {
      return handleError(error, 'Failed to update settings');
    }
  }, [handleError]);

  // System
  const testFFmpeg = useCallback(async (): Promise<{ success: boolean; version?: string; error?: string }> => {
    try {
      const response = await apiClient.post('/system/test-ffmpeg');
      return response.data;
    } catch (error) {
      return handleError(error, 'Failed to test FFmpeg');
    }
  }, [handleError]);

  const testAPIKey = useCallback(async (provider: string): Promise<{ success: boolean; error?: string }> => {
    try {
      const response = await apiClient.post('/system/test-api-key', { provider });
      return response.data;
    } catch (error) {
      return handleError(error, 'Failed to test API key');
    }
  }, [handleError]);

  return {
    // Health
    getHealth,
    // Videos
    getVideos,
    getVideo,
    deleteVideo,
    // Jobs
    getJobs,
    createJob,
    cancelJob,
    retryJob,
    // Clips
    getClips,
    generateClips,
    getClipsForReview,
    approveClip,
    rejectClip,
    updateClip,
    renderClip,
    deleteClip,
    // Exports
    getExports,
    deleteExport,
    retryExport,
    openExportFolder,
    // Projects
    getProjects,
    createProject,
    deleteProject,
    // Settings
    getSettings,
    updateSettings,
    // System
    testFFmpeg,
    testAPIKey,
  };
}