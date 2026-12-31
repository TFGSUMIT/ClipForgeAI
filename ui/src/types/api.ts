export interface HealthStatus {
  backend: 'online' | 'offline';
  database: 'connected' | 'disconnected';
  ffmpeg: { available: boolean; version?: string };
  cloudAI: { configured: boolean; provider?: string };
}

export interface VideoItem {
  id: string;
  title: string;
  duration: number;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  thumbnail?: string;
  createdAt: string;
  sourceType: 'local' | 'youtube' | 'twitch' | 'kick';
  fileSize: number;
  platform?: string;
  channelName?: string;
}

export interface JobItem {
  id: string;
  videoId: string;
  videoTitle: string;
  type: 'transcribe' | 'generate_clips' | 'render' | 'export';
  status: 'queued' | 'running' | 'completed' | 'failed' | 'cancelled';
  progress: number;
  currentStage?: string;
  createdAt: string;
  error?: string;
}

export interface ClipCandidate {
  id: string;
  videoId: string;
  title: string;
  startTime: number;
  endTime: number;
  duration: number;
  score: number;
  hook: string;
  description: string;
  category: string;
  reason: string;
  status: 'candidate' | 'rendering' | 'rendered' | 'failed';
  thumbnail?: string;
}

export interface Clip {
  id: string;
  videoId: string;
  videoTitle: string;
  title: string;
  startTime: number;
  endTime: number;
  duration: number;
  score: number;
  hook: string;
  description: string;
  category: string;
  status: 'pending' | 'approved' | 'rejected' | 'rendered';
  filePath?: string;
  thumbnail?: string;
  captionStyle?: string;
}

export interface ExportRecord {
  id: string;
  clipId: string;
  clipTitle: string;
  videoTitle: string;
  preset: string;
  filePath: string;
  fileSize: number;
  status: 'completed' | 'failed' | 'exporting';
  progress: number;
  error?: string;
  createdAt: string;
  duration: number;
}

export interface Project {
  id: string;
  name: string;
  videoCount: number;
  clipCount: number;
  status: 'active' | 'completed' | 'archived';
  createdAt: string;
  updatedAt: string;
}

export interface SettingsData {
  app: {
    dataDir: string;
    logLevel: string;
    checkUpdates: boolean;
  };
  video: {
    encoder: string;
    parallelRenders: number;
    defaultPreset: string;
    ffmpegPath: string;
  };
  tracking: {
    detector: string;
    sampleFps: number;
    shotDetectThreshold: number;
    maxPanSpeed: number;
    deadZone: number;
  };
  transcription: {
    provider: string;
    model: string;
    language: string;
  };
  ai: {
    llmProvider: string;
    scoringModel: string;
    translationModel: string;
    editModel: string;
    temperature: number;
    maxTokens: number;
  };
  scoring: {
    weights: {
      text: number;
      visual: number;
      reaction: number;
      audio: number;
      engagement: number;
    };
    minScore: number;
    maxClipsPerVideo: number;
    minDuration: number;
    maxDuration: number;
    actionBonus: number;
    audienceBonus: number;
    creatorContextMax: number;
    rerankPool: number;
  };
  clips: {
    captions: boolean;
    vertical: boolean;
    outro: boolean;
    captionStyle: string;
  };
  queue: {
    maxConcurrent: number;
    prefetchEnabled: boolean;
    retryLimit: number;
  };
  publish: {
    youtubeEnabled: boolean;
    youtubeClientSecret: string;
    youtubeDailyLimit: number;
  };
  editor: {
    enabled: boolean;
    animationLibrary: string;
  };
}

export interface CreateJobPayload {
  type: 'process_video';
  payload: {
    url?: string;
    file?: string;
    sourceType: 'url' | 'local';
  };
}

export interface GenerateClipsOptions {
  duration: number;
  minScore: number;
  focus?: string;
}

export interface WebSocketEvent {
  job_id: number;
  stage: string;
  progress: number;
  message: string;
  clip?: number;
  total_clips?: number;
}