import { 
  Settings as SettingsIcon, 
  Video, 
  Mic, 
  Brain, 
  Sparkles, 
  FileOutput, 
  Globe, 
  Key, 
  Save, 
  Loader2,
  AlertCircle,
  CheckCircle,
  XCircle,
  ExternalLink,
  FolderOpen,
  HardDrive,
  Cpu,
  Zap,
  Database,
  Cloud,
  Music,
  Layers,
  Bell,
  Shield,
  User,
  Palette
} from 'lucide-react';
import { useState, useEffect } from 'react';
import { 
  Card, 
  CardHeader, 
  CardTitle, 
  CardDescription, 
  CardContent, 
  CardFooter,
  Button, 
  Badge, 
  Input, 
  Textarea, 
  Select, 
  Modal,
  Progress,
  Skeleton
} from '@components/ui';
import { useApi } from '@hooks/useApi';
import { useStore } from '@store/useStore';
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@components/ui/Tabs';
import clsx from 'clsx';

interface SettingsData {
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

const tabs = [
  { id: 'general', label: 'General', icon: SettingsIcon },
  { id: 'video', label: 'Video', icon: Video },
  { id: 'transcription', label: 'Transcription', icon: Mic },
  { id: 'ai', label: 'AI Models', icon: Brain },
  { id: 'scoring', label: 'Scoring', icon: Sparkles },
  { id: 'clips', label: 'Clips', icon: FileOutput },
  { id: 'queue', label: 'Queue', icon: Layers },
  { id: 'publish', label: 'Publishing', icon: Globe },
  { id: 'api-keys', label: 'API Keys', icon: Key },
  { id: 'editor', label: 'Editor', icon: Palette },
  { id: 'advanced', label: 'Advanced', icon: Shield },
] as const;

export function Settings() {
  const { getSettings, updateSettings, testFFmpeg, testAPIKey } = useApi();
  const { addNotification } = useStore();
  
  const [settings, setSettings] = useState<SettingsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [activeTab, setActiveTab] = useState('general');
  const [testingFFmpeg, setTestingFFmpeg] = useState(false);
  const [ffmpegTestResult, setFfmpegTestResult] = useState<{ success: boolean; version?: string; error?: string } | null>(null);
  const [testingKeys, setTestingKeys] = useState<Record<string, boolean>>({});
  const [keyTestResults, setKeyTestResults] = useState<Record<string, { success: boolean; error?: string }>>({});

  const fetchSettings = async () => {
    try {
      const data = await getSettings();
      setSettings(data);
    } catch (error) {
      console.error('Failed to fetch settings:', error);
      addNotification({ type: 'error', message: 'Failed to load settings' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSettings();
  }, []);

  const handleSave = async () => {
    if (!settings) return;
    setSaving(true);
    try {
      await updateSettings(settings);
      addNotification({ type: 'success', message: 'Settings saved successfully' });
    } catch (error) {
      addNotification({ type: 'error', message: 'Failed to save settings' });
    } finally {
      setSaving(false);
    }
  };

  const handleChange = (section: string, key: string, value: any) => {
    setSettings(prev => prev ? {
      ...prev,
      [section]: {
        ...prev[section as keyof SettingsData],
        [key]: value,
      },
    } as SettingsData : null);
  };

  const handleNestedChange = (section: string, nestedKey: string, key: string, value: any) => {
    setSettings(prev => prev ? {
      ...prev,
      [section]: {
        ...prev[section as keyof SettingsData],
        [nestedKey]: {
          ...(prev[section as keyof SettingsData] as any)[nestedKey],
          [key]: value,
        },
      },
    } as SettingsData : null);
  };

  const runFFmpegTest = async () => {
    setTestingFFmpeg(true);
    setFfmpegTestResult(null);
    try {
      const result = await testFFmpeg();
      setFfmpegTestResult(result);
      addNotification({ 
        type: result.success ? 'success' : 'error', 
        message: result.success ? `FFmpeg detected: ${result.version}` : `FFmpeg test failed: ${result.error}` 
      });
    } catch (error) {
      setFfmpegTestResult({ success: false, error: 'Test failed' });
      addNotification({ type: 'error', message: 'FFmpeg test failed' });
    } finally {
      setTestingFFmpeg(false);
    }
  };

  const runAPIKeyTest = async (provider: string) => {
    setTestingKeys(prev => ({ ...prev, [provider]: true }));
    try {
      const result = await testAPIKey(provider);
      setKeyTestResults(prev => ({ ...prev, [provider]: result }));
      addNotification({ 
        type: result.success ? 'success' : 'error', 
        message: result.success ? `${provider} API key valid` : `${provider} API key invalid: ${result.error}` 
      });
    } catch (error) {
      setKeyTestResults(prev => ({ ...prev, [provider]: { success: false, error: 'Test failed' } }));
      addNotification({ type: 'error', message: `${provider} API key test failed` });
    } finally {
      setTestingKeys(prev => ({ ...prev, [provider]: false }));
    }
  };

  if (loading) {
    return (
      <div className="page-content animate-fade-in">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="page-title">Settings</h1>
            <p className="page-subtitle">Configure ClipForge AI</p>
          </div>
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
          <Card className="lg:col-span-1">
            <CardContent className="py-4">
              <div className="space-y-2">
                {tabs.map(() => <Skeleton className="h-10 w-full" />)}
              </div>
            </CardContent>
          </Card>
          <Card className="lg:col-span-3">
            <CardContent><Skeleton className="h-64 w-full" /></CardContent>
          </Card>
        </div>
      </div>
    );
  }

  return (
    <div className="page-content animate-fade-in">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="page-title">Settings</h1>
          <p className="page-subtitle">Configure ClipForge AI</p>
        </div>
        <Button onClick={handleSave} loading={saving} disabled={!settings}>
          <Save className="w-4 h-4" />
          Save Changes
        </Button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Sidebar Tabs */}
        <Card className="lg:col-span-1">
          <CardContent className="p-2">
            <nav className="space-y-1" role="tablist">
              {tabs.map((tab) => (
                <button
                  key={tab.id}
                  role="tab"
                  aria-selected={activeTab === tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={clsx(
                    'w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors',
                    activeTab === tab.id
                      ? 'bg-background-hover text-accent border-l-2 border-accent'
                      : 'text-foreground-muted hover:text-foreground hover:bg-background-tertiary'
                  )}
                >
                  <tab.icon className="w-5 h-5 flex-shrink-0" />
                  {tab.label}
                </button>
              ))}
            </nav>
          </CardContent>
        </Card>

        {/* Tab Content */}
        <Card className="lg:col-span-3">
          <CardContent className="p-6">
            {activeTab === 'general' && settings && (
              <div className="space-y-6 max-w-2xl">
                <div>
                  <h3 className="text-lg font-semibold text-foreground mb-4">Data Directory</h3>
                  <div className="flex items-center gap-3">
                    <Input
                      label="Data Directory"
                      value={settings.app.dataDir}
                      onChange={(e) => handleChange('app', 'dataDir', e.target.value)}
                      helperText="Where videos, transcripts, and clips are stored"
                    />
                    <Button variant="secondary" size="sm">
                      <FolderOpen className="w-4 h-4" />
                    </Button>
                  </div>
                </div>

                <div>
                  <h3 className="text-lg font-semibold text-foreground mb-4">Application</h3>
                  <div className="space-y-4">
                    <Select
                      label="Log Level"
                      value={settings.app.logLevel}
                      onChange={(v) => handleChange('app', 'logLevel', v)}
                      options={[
                        { value: 'DEBUG', label: 'Debug' },
                        { value: 'INFO', label: 'Info' },
                        { value: 'WARNING', label: 'Warning' },
                        { value: 'ERROR', label: 'Error' },
                      ]}
                    />
                    <label className="flex items-center gap-3 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={settings.app.checkUpdates}
                        onChange={(e) => handleChange('app', 'checkUpdates', e.target.checked)}
                        className="w-4 h-4 rounded border-border bg-background-tertiary text-accent focus:ring-accent"
                      />
                      <span className="text-foreground">Check for updates automatically</span>
                    </label>
                  </div>
                </div>
              </div>
            )}

            {activeTab === 'video' && settings && (
              <div className="space-y-6 max-w-2xl">
                <div>
                  <h3 className="text-lg font-semibold text-foreground mb-4">Encoder Settings</h3>
                  <div className="space-y-4">
                    <Select
                      label="Video Encoder"
                      value={settings.video.encoder}
                      onChange={(v) => handleChange('video', 'encoder', v)}
                      options={[
                        { value: 'auto', label: 'Auto-detect' },
                        { value: 'nvenc', label: 'NVIDIA NVENC' },
                        { value: 'amf', label: 'AMD AMF' },
                        { value: 'qsv', label: 'Intel Quick Sync' },
                        { value: 'cpu', label: 'CPU (libx264)' },
                      ]}
                    />
                    <Input
                      type="number"
                      label="Parallel Renders"
                      value={settings.video.parallelRenders}
                      onChange={(e) => handleChange('video', 'parallelRenders', parseInt(e.target.value) || 1)}
                      helperText="Number of concurrent clip renders (1-8)"
                    />
                    <Select
                      label="Default Export Preset"
                      value={settings.video.defaultPreset}
                      onChange={(v) => handleChange('video', 'defaultPreset', v)}
                      options={[
                        { value: 'youtube_shorts', label: 'YouTube Shorts (1080x1920)' },
                        { value: 'tiktok', label: 'TikTok (1080x1920)' },
                        { value: 'instagram_reels', label: 'Instagram Reels (1080x1920)' },
                        { value: 'twitter', label: 'Twitter/X (1280x720)' },
                        { value: 'archival', label: 'Archival (Source Quality)' },
                      ]}
                    />
                  </div>
                </div>

                <div>
                  <h3 className="text-lg font-semibold text-foreground mb-4">FFmpeg</h3>
                  <div className="flex items-center gap-3">
                    <Input
                      label="FFmpeg Path"
                      value={settings.video.ffmpegPath}
                      onChange={(e) => handleChange('video', 'ffmpegPath', e.target.value)}
                      placeholder="Auto-detect from PATH"
                      helperText="Leave empty to auto-detect"
                    />
                    <Button variant="secondary" onClick={runFFmpegTest} loading={testingFFmpeg}>
                      <Zap className="w-4 h-4" /> Test FFmpeg
                    </Button>
                  </div>
                  {ffmpegTestResult && (
                    <div className={clsx('mt-3 p-3 rounded-lg', ffmpegTestResult.success ? 'bg-success/10 border border-success/30' : 'bg-destructive/10 border border-destructive/30')}>
                      <div className="flex items-center gap-2">
                        {ffmpegTestResult.success ? (
                          <CheckCircle className="w-5 h-5 text-success" />
                        ) : (
                          <XCircle className="w-5 h-5 text-destructive" />
                        )}
                        <span className={clsx('text-sm', ffmpegTestResult.success ? 'text-success' : 'text-destructive')}>
                          {ffmpegTestResult.success ? `FFmpeg ${ffmpegTestResult.version} detected` : `Error: ${ffmpegTestResult.error}`}
                        </span>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}

            {activeTab === 'transcription' && settings && (
              <div className="space-y-6 max-w-2xl">
                <div>
                  <h3 className="text-lg font-semibold text-foreground mb-4">Transcription Provider</h3>
                  <div className="space-y-4">
                    <Select
                      label="Provider"
                      value={settings.transcription.provider}
                      onChange={(v) => handleChange('transcription', 'provider', v)}
                      options={[
                        { value: 'openrouter', label: 'OpenRouter (Multi-provider)' },
                        { value: 'openai', label: 'OpenAI Whisper' },
                        { value: 'groq', label: 'Groq Whisper' },
                      ]}
                    />
                    <Select
                      label="Model"
                      value={settings.transcription.model}
                      onChange={(v) => handleChange('transcription', 'model', v)}
                      options={[
                        { value: 'whisper-1', label: 'Whisper v1 (OpenAI)' },
                        { value: 'whisper-large-v3', label: 'Whisper Large v3' },
                        { value: 'whisper-large-v3-turbo', label: 'Whisper Large v3 Turbo' },
                      ]}
                    />
                    <Select
                      label="Language"
                      value={settings.transcription.language}
                      onChange={(v) => handleChange('transcription', 'language', v)}
                      options={[
                        { value: 'auto', label: 'Auto-detect' },
                        { value: 'en', label: 'English' },
                        { value: 'es', label: 'Spanish' },
                        { value: 'fr', label: 'French' },
                        { value: 'de', label: 'German' },
                        { value: 'zh', label: 'Chinese' },
                        { value: 'ja', label: 'Japanese' },
                        { value: 'ko', label: 'Korean' },
                      ]}
                    />
                  </div>
                </div>
              </div>
            )}

            {activeTab === 'ai' && settings && (
              <div className="space-y-6 max-w-2xl">
                <div>
                  <h3 className="text-lg font-semibold text-foreground mb-4">LLM Provider</h3>
                  <Select
                    label="Default LLM Provider"
                    value={settings.ai.llmProvider}
                    onChange={(v) => handleChange('ai', 'llmProvider', v)}
                    options={[
                      { value: 'openrouter', label: 'OpenRouter (Recommended)' },
                      { value: 'openai', label: 'OpenAI' },
                      { value: 'anthropic', label: 'Anthropic' },
                      { value: 'google', label: 'Google Gemini' },
                      { value: 'groq', label: 'Groq' },
                    ]}
                  />
                </div>

                <div>
                  <h3 className="text-lg font-semibold text-foreground mb-4">Models</h3>
                  <div className="space-y-4">
                    <Select
                      label="Scoring Model"
                      value={settings.ai.scoringModel}
                      onChange={(v) => handleChange('ai', 'scoringModel', v)}
                      options={[
                        { value: 'anthropic/claude-3.5-sonnet', label: 'Claude 3.5 Sonnet' },
                        { value: 'openai/gpt-4o', label: 'GPT-4o' },
                        { value: 'google/gemini-1.5-pro', label: 'Gemini 1.5 Pro' },
                        { value: 'meta-llama/llama-3.1-70b', label: 'Llama 3.1 70B' },
                      ]}
                    />
                    <Select
                      label="Translation Model"
                      value={settings.ai.translationModel}
                      onChange={(v) => handleChange('ai', 'translationModel', v)}
                      options={[
                        { value: 'google/gemini-1.5-flash', label: 'Gemini 1.5 Flash' },
                        { value: 'openai/gpt-4o-mini', label: 'GPT-4o Mini' },
                        { value: 'anthropic/claude-3.5-haiku', label: 'Claude 3.5 Haiku' },
                      ]}
                    />
                    <Select
                      label="Edit Model"
                      value={settings.ai.editModel}
                      onChange={(v) => handleChange('ai', 'editModel', v)}
                      options={[
                        { value: 'openai/gpt-4o', label: 'GPT-4o' },
                        { value: 'anthropic/claude-3.5-sonnet', label: 'Claude 3.5 Sonnet' },
                      ]}
                    />
                  </div>
                </div>

                <div>
                  <h3 className="text-lg font-semibold text-foreground mb-4">Generation Parameters</h3>
                  <div className="space-y-4">
                    <div>
                      <label className="label">Temperature: {settings.ai.temperature}</label>
                      <input
                        type="range"
                        min="0"
                        max="1"
                        step="0.1"
                        value={settings.ai.temperature}
                        onChange={(e) => handleChange('ai', 'temperature', parseFloat(e.target.value))}
                        className="w-full h-2 bg-background-tertiary rounded-lg appearance-none accent-accent"
                      />
                    </div>
                    <Input
                      type="number"
                      label="Max Tokens"
                      value={settings.ai.maxTokens}
                      onChange={(e) => handleChange('ai', 'maxTokens', parseInt(e.target.value) || 4096)}
                    />
                  </div>
                </div>
              </div>
            )}

            {activeTab === 'scoring' && settings && (
              <div className="space-y-6 max-w-2xl">
                <div>
                  <h3 className="text-lg font-semibold text-foreground mb-4">Fusion Weights</h3>
                  <p className="text-sm text-foreground-muted mb-4">Weights must sum to 1.0</p>
                  <div className="space-y-4">
                    {Object.entries(settings.scoring.weights).map(([key, value]) => (
                      <div key={key}>
                        <label className="label flex justify-between">
                          <span>{key.charAt(0).toUpperCase() + key.slice(1)}</span>
                          <span className="font-mono text-accent">{(value * 100).toFixed(0)}%</span>
                        </label>
                        <input
                          type="range"
                          min="0"
                          max="1"
                          step="0.05"
                          value={value}
                          onChange={(e) => handleNestedChange('scoring', 'weights', key, parseFloat(e.target.value))}
                          className="w-full h-2 bg-background-tertiary rounded-lg appearance-none accent-accent"
                        />
                      </div>
                    ))}
                  </div>
                </div>

                <div>
                  <h3 className="text-lg font-semibold text-foreground mb-4">Thresholds & Bonuses</h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <Input
                      type="number"
                      label="Minimum Score"
                      value={settings.scoring.minScore}
                      onChange={(e) => handleChange('scoring', 'minScore', parseInt(e.target.value) || 55)}
                    />
                    <Input
                      type="number"
                      label="Max Clips per Video (0 = unlimited)"
                      value={settings.scoring.maxClipsPerVideo}
                      onChange={(e) => handleChange('scoring', 'maxClipsPerVideo', parseInt(e.target.value) || 0)}
                    />
                    <Input
                      type="number"
                      label="Min Duration (seconds)"
                      value={settings.scoring.minDuration}
                      onChange={(e) => handleChange('scoring', 'minDuration', parseInt(e.target.value) || 10)}
                    />
                    <Input
                      type="number"
                      label="Max Duration (seconds)"
                      value={settings.scoring.maxDuration}
                      onChange={(e) => handleChange('scoring', 'maxDuration', parseInt(e.target.value) || 60)}
                    />
                    <Input
                      type="number"
                      label="Action Bonus"
                      value={settings.scoring.actionBonus}
                      onChange={(e) => handleChange('scoring', 'actionBonus', parseInt(e.target.value) || 10)}
                    />
                    <Input
                      type="number"
                      label="Audience Bonus"
                      value={settings.scoring.audienceBonus}
                      onChange={(e) => handleChange('scoring', 'audienceBonus', parseInt(e.target.value) || 8)}
                    />
                    <Input
                      type="number"
                      label="Creator Context Max"
                      value={settings.scoring.creatorContextMax}
                      onChange={(e) => handleChange('scoring', 'creatorContextMax', parseInt(e.target.value) || 6)}
                    />
                    <Input
                      type="number"
                      label="Rerank Pool Size"
                      value={settings.scoring.rerankPool}
                      onChange={(e) => handleChange('scoring', 'rerankPool', parseInt(e.target.value) || 8)}
                    />
                  </div>
                </div>
              </div>
            )}

            {activeTab === 'clips' && settings && (
              <div className="space-y-6 max-w-2xl">
                <div>
                  <h3 className="text-lg font-semibold text-foreground mb-4">Clip Output</h3>
                  <div className="space-y-4">
                    <label className="flex items-center gap-3 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={settings.clips.captions}
                        onChange={(e) => handleChange('clips', 'captions', e.target.checked)}
                        className="w-4 h-4 rounded border-border bg-background-tertiary text-accent focus:ring-accent"
                      />
                      <span className="text-foreground">Generate captions by default</span>
                    </label>
                    <label className="flex items-center gap-3 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={settings.clips.vertical}
                        onChange={(e) => handleChange('clips', 'vertical', e.target.checked)}
                        className="w-4 h-4 rounded border-border bg-background-tertiary text-accent focus:ring-accent"
                      />
                      <span className="text-foreground">Vertical (9:16) output</span>
                    </label>
                    <label className="flex items-center gap-3 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={settings.clips.outro}
                        onChange={(e) => handleChange('clips', 'outro', e.target.checked)}
                        className="w-4 h-4 rounded border-border bg-background-tertiary text-accent focus:ring-accent"
                      />
                      <span className="text-foreground">Append outro/end card</span>
                    </label>
                    <Select
                      label="Default Caption Style"
                      value={settings.clips.captionStyle}
                      onChange={(v) => handleChange('clips', 'captionStyle', v)}
                      options={[
                        { value: 'default', label: 'Default' },
                        { value: 'tiktok', label: 'TikTok Style' },
                        { value: 'youtube', label: 'YouTube Style' },
                        { value: 'instagram', label: 'Instagram Style' },
                        { value: 'minimal', label: 'Minimal' },
                        { value: 'karaoke', label: 'Karaoke' },
                      ]}
                    />
                  </div>
                </div>
              </div>
            )}

            {activeTab === 'queue' && settings && (
              <div className="space-y-6 max-w-2xl">
                <div>
                  <h3 className="text-lg font-semibold text-foreground mb-4">Queue Settings</h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <Input
                      type="number"
                      label="Max Concurrent Jobs"
                      value={settings.queue.maxConcurrent}
                      onChange={(e) => handleChange('queue', 'maxConcurrent', parseInt(e.target.value) || 1)}
                    />
                    <Input
                      type="number"
                      label="Retry Limit"
                      value={settings.queue.retryLimit}
                      onChange={(e) => handleChange('queue', 'retryLimit', parseInt(e.target.value) || 3)}
                    />
                  </div>
                  <div className="space-y-4 mt-4">
                    <label className="flex items-center gap-3 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={settings.queue.prefetchEnabled}
                        onChange={(e) => handleChange('queue', 'prefetchEnabled', e.target.checked)}
                        className="w-4 h-4 rounded border-border bg-background-tertiary text-accent focus:ring-accent"
                      />
                      <span className="text-foreground">Prefetch next video during rendering</span>
                    </label>
                  </div>
                </div>
              </div>
            )}

            {activeTab === 'publish' && settings && (
              <div className="space-y-6 max-w-2xl">
                <div>
                  <h3 className="text-lg font-semibold text-foreground mb-4">YouTube Publishing</h3>
                  <div className="space-y-4">
                    <label className="flex items-center gap-3 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={settings.publish.youtubeEnabled}
                        onChange={(e) => handleChange('publish', 'youtubeEnabled', e.target.checked)}
                        className="w-4 h-4 rounded border-border bg-background-tertiary text-accent focus:ring-accent"
                      />
                      <span className="text-foreground">Enable YouTube publishing</span>
                    </label>
                    <Input
                      label="Client Secret Path"
                      value={settings.publish.youtubeClientSecret}
                      onChange={(e) => handleChange('publish', 'youtubeClientSecret', e.target.value)}
                      placeholder="Path to OAuth client secret JSON"
                      helperText="Download from Google Cloud Console"
                    />
                    <Input
                      type="number"
                      label="Daily Upload Limit"
                      value={settings.publish.youtubeDailyLimit}
                      onChange={(e) => handleChange('publish', 'youtubeDailyLimit', parseInt(e.target.value) || 6)}
                    />
                  </div>
                </div>
              </div>
            )}

            {activeTab === 'api-keys' && (
              <div className="space-y-6 max-w-2xl">
                <div>
                  <h3 className="text-lg font-semibold text-foreground mb-4">Cloud AI API Keys</h3>
                  <p className="text-sm text-foreground-muted mb-4">Keys are stored securely in your OS keychain (DPAPI on Windows). Never exposed to the frontend.</p>
                  <div className="space-y-4">
                    {[
                      { id: 'openrouter', name: 'OpenRouter', description: 'Multi-provider LLM access (recommended)', env: 'OPENROUTER_API_KEY' },
                      { id: 'openai', name: 'OpenAI', description: 'GPT-4o, Whisper, TTS', env: 'OPENAI_API_KEY' },
                      { id: 'anthropic', name: 'Anthropic', description: 'Claude 3.5 Sonnet/Haiku', env: 'ANTHROPIC_API_KEY' },
                      { id: 'google', name: 'Google', description: 'Gemini Pro/Flash', env: 'GOOGLE_API_KEY' },
                      { id: 'groq', name: 'Groq', description: 'Fast Whisper, Llama', env: 'GROQ_API_KEY' },
                      { id: 'elevenlabs', name: 'ElevenLabs', description: 'High-quality TTS', env: 'ELEVENLABS_API_KEY' },
                    ].map((provider) => (
                      <div key={provider.id} className="flex items-center justify-between p-4 bg-background-tertiary/50 rounded-lg">
                        <div className="flex-1">
                          <div className="flex items-center gap-2">
                            <span className="font-medium text-foreground">{provider.name}</span>
                            <Badge variant="neutral" className="text-xs">{provider.env}</Badge>
                          </div>
                          <p className="text-sm text-foreground-muted mt-1">{provider.description}</p>
                        </div>
                        <Button 
                          variant="ghost" 
                          size="sm" 
                          onClick={() => runAPIKeyTest(provider.id)} 
                          loading={testingKeys[provider.id]}
                        >
                          Test
                        </Button>
                      </div>
                    ))}
                  </div>
                  {Object.entries(keyTestResults).map(([provider, result]) => (
                    <div key={provider} className={clsx('p-3 rounded-lg', result.success ? 'bg-success/10 border border-success/30' : 'bg-destructive/10 border border-destructive/30')}>
                      <div className="flex items-center gap-2">
                        {result.success ? (
                          <CheckCircle className="w-5 h-5 text-success" />
                        ) : (
                          <XCircle className="w-5 h-5 text-destructive" />
                        )}
                        <span className={clsx('text-sm', result.success ? 'text-success' : 'text-destructive')}>
                          {provider}: {result.success ? 'Valid' : `Invalid - ${result.error}`}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {activeTab === 'editor' && settings && (
              <div className="space-y-6 max-w-2xl">
                <div>
                  <h3 className="text-lg font-semibold text-foreground mb-4">Editor Settings</h3>
                  <div className="space-y-4">
                    <label className="flex items-center gap-3 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={settings.editor.enabled}
                        onChange={(e) => handleChange('editor', 'enabled', e.target.checked)}
                        className="w-4 h-4 rounded border-border bg-background-tertiary text-accent focus:ring-accent"
                      />
                      <span className="text-foreground">Enable embedded video editor</span>
                    </label>
                    <Select
                      label="Animation Library"
                      value={settings.editor.animationLibrary}
                      onChange={(v) => handleChange('editor', 'animationLibrary', v)}
                      options={[
                        { value: 'local', label: 'Local (Built-in)' },
                        { value: 'hyperframes', label: 'HyperFrames (Cloud)' },
                      ]}
                    />
                  </div>
                </div>
              </div>
            )}

            {activeTab === 'advanced' && settings && (
              <div className="space-y-6 max-w-2xl">
                <div>
                  <h3 className="text-lg font-semibold text-foreground mb-4">System Information</h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <Card variant="hover">
                      <CardContent className="p-4">
                        <div className="flex items-center gap-3">
                          <div className="w-10 h-10 rounded-lg bg-blue-500/20 flex items-center justify-center">
                            <Database className="w-5 h-5 text-blue-400" />
                          </div>
                          <div>
                            <p className="font-medium text-foreground">Database</p>
                            <p className="text-sm text-foreground-muted">SQLite (Local)</p>
                          </div>
                        </div>
                      </CardContent>
                    </Card>
                    <Card variant="hover">
                      <CardContent className="p-4">
                        <div className="flex items-center gap-3">
                          <div className="w-10 h-10 rounded-lg bg-purple-500/20 flex items-center justify-center">
                            <Cloud className="w-5 h-5 text-purple-400" />
                          </div>
                          <div>
                            <p className="font-medium text-foreground">AI Processing</p>
                            <p className="text-sm text-foreground-muted">Cloud APIs</p>
                          </div>
                        </div>
                      </CardContent>
                    </Card>
                    <Card variant="hover">
                      <CardContent className="p-4">
                        <div className="flex items-center gap-3">
                          <div className="w-10 h-10 rounded-lg bg-green-500/20 flex items-center justify-center">
                            <Cpu className="w-5 h-5 text-green-400" />
                          </div>
                          <div>
                            <p className="font-medium text-foreground">Video Encoding</p>
                            <p className="text-sm text-foreground-muted">FFmpeg (Hardware Accel)</p>
                          </div>
                        </div>
                      </CardContent>
                    </Card>
                    <Card variant="hover">
                      <CardContent className="p-4">
                        <div className="flex items-center gap-3">
                          <div className="w-10 h-10 rounded-lg bg-yellow-500/20 flex items-center justify-center">
                            <HardDrive className="w-5 h-5 text-yellow-400" />
                          </div>
                          <div>
                            <p className="font-medium text-foreground">Storage</p>
                            <p className="text-sm text-foreground-muted">Local Filesystem</p>
                          </div>
                        </div>
                      </CardContent>
                    </Card>
                  </div>
                </div>

                <div>
                  <h3 className="text-lg font-semibold text-foreground mb-4">Danger Zone</h3>
                  <Card variant="hover" className="border-destructive/30">
                    <CardContent className="p-4">
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="font-medium text-destructive">Reset All Settings</p>
                          <p className="text-sm text-foreground-muted">Restore all settings to defaults. This cannot be undone.</p>
                        </div>
                        <Button variant="destructive">Reset</Button>
                      </div>
                    </CardContent>
                  </Card>
                  <Card variant="hover" className="border-destructive/30">
                    <CardContent className="p-4">
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="font-medium text-destructive">Clear All Data</p>
                          <p className="text-sm text-foreground-muted">Delete all videos, clips, transcripts, and database. This cannot be undone.</p>
                        </div>
                        <Button variant="destructive">Clear Data</Button>
                      </div>
                    </CardContent>
                  </Card>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}