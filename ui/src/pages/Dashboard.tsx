import { 
  Video, 
  ClipboardCheck, 
  Sparkles, 
  Download, 
  Plus, 
  Upload, 
  ExternalLink,
  Settings,
  AlertCircle,
  CheckCircle,
  XCircle,
  Loader2,
  ChevronRight,
  FileVideo,
  Trash2,
  MoreVertical
} from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { 
  Card, 
  CardHeader, 
  CardTitle, 
  CardDescription, 
  CardContent, 
  CardFooter,
  Button, 
  Badge, 
  Progress, 
  Dropdown, 
  Modal,
  Skeleton,
  SkeletonVideoCard,
  SkeletonTable,
  Select,
  Input,
} from '@components/ui';
import { useApi } from '@hooks/useApi';
import { useStore } from '@store/useStore';
import type { VideoItem, JobItem, HealthStatus } from '@types';
import clsx from 'clsx';

export function Dashboard() {
  const { getHealth, getVideos, getJobs, createJob, deleteVideo } = useApi();
  const { addNotification } = useStore();
  
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [videos, setVideos] = useState<VideoItem[]>([]);
  const [jobs, setJobs] = useState<JobItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [importModalOpen, setImportModalOpen] = useState(false);
  const [importUrl, setImportUrl] = useState('');
  const [importFile, setImportFile] = useState<File | null>(null);
  const [importType, setImportType] = useState<'url' | 'file'>('url');
  const [importing, setImporting] = useState(false);

  // Fetch data on mount
  const fetchData = async () => {
    try {
      const [healthRes, videosRes, jobsRes] = await Promise.all([
        getHealth(),
        getVideos(),
        getJobs(),
      ]);
      setHealth(healthRes);
      setVideos(videosRes);
      setJobs(jobsRes);
    } catch (error) {
      console.error('Failed to fetch dashboard data:', error);
      addNotification({ type: 'error', message: 'Failed to load dashboard data' });
    } finally {
      setLoading(false);
    }
  };

  // Poll for updates
  const pollData = async () => {
    try {
      const [healthRes, videosRes, jobsRes] = await Promise.all([
        getHealth(),
        getVideos(),
        getJobs(),
      ]);
      setHealth(healthRes);
      setVideos(videosRes);
      setJobs(jobsRes);
    } catch (error) {
      console.error('Polling failed:', error);
    }
  };

  // Set up polling
  React.useEffect(() => {
    fetchData();
    const interval = setInterval(pollData, 5000);
    return () => clearInterval(interval);
  }, []);

  const handleImportUrl = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!importUrl.trim()) return;
    
    setImporting(true);
    try {
      await createJob({
        type: 'process_video',
        payload: { url: importUrl.trim(), sourceType: 'url' },
      });
      setImportUrl('');
      setImportModalOpen(false);
      addNotification({ type: 'success', message: 'Video queued for processing' });
      fetchData();
    } catch (error) {
      addNotification({ type: 'error', message: 'Failed to queue video' });
    } finally {
      setImporting(false);
    }
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setImportFile(file);
    }
  };

  const handleImportFile = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!importFile) return;
    
    setImporting(true);
    try {
      // For local files, we'd upload them first
      // This is a placeholder - actual implementation would upload to backend
      const formData = new FormData();
      formData.append('file', importFile);
      
      await createJob({
        type: 'process_video',
        payload: { file: importFile.name, sourceType: 'local' },
      });
      
      setImportFile(null);
      setImportModalOpen(false);
      addNotification({ type: 'success', message: 'Video queued for processing' });
      fetchData();
    } catch (error) {
      addNotification({ type: 'error', message: 'Failed to queue video' });
    } finally {
      setImporting(false);
    }
  };

  const handleDeleteVideo = async (videoId: string) => {
    if (!confirm('Are you sure you want to delete this video and all its clips?')) return;
    
    try {
      await deleteVideo(videoId);
      addNotification({ type: 'success', message: 'Video deleted' });
      fetchData();
    } catch (error) {
      addNotification({ type: 'error', message: 'Failed to delete video' });
    }
  };

  const formatDuration = (seconds: number) => {
    const hrs = Math.floor(seconds / 3600);
    const mins = Math.floor((seconds % 3600) / 60);
    const secs = Math.floor(seconds % 60);
    if (hrs > 0) return `${hrs}:${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const getStatusBadge = (status: VideoItem['status']) => {
    switch (status) {
      case 'completed':
        return <Badge variant="success">Completed</Badge>;
      case 'processing':
        return <Badge variant="warning">Processing</Badge>;
      case 'pending':
        return <Badge variant="info">Pending</Badge>;
      case 'failed':
        return <Badge variant="destructive">Failed</Badge>;
    }
  };

  const getJobStatusBadge = (status: JobItem['status']) => {
    switch (status) {
      case 'completed':
        return <Badge variant="success">Done</Badge>;
      case 'running':
        return <Badge variant="warning">Running</Badge>;
      case 'queued':
        return <Badge variant="info">Queued</Badge>;
      case 'failed':
        return <Badge variant="destructive">Failed</Badge>;
      case 'cancelled':
        return <Badge variant="neutral">Cancelled</Badge>;
    }
  };

  if (loading) {
    return (
      <div className="page-content animate-fade-in">
        <div className="page-header">
          <h1 className="page-title">Dashboard</h1>
          <p className="page-subtitle">Loading...</p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
          {[1, 2, 3, 4].map((i) => <Skeleton className="h-24" key={i} />)}
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card>
            <CardHeader>
              <CardTitle>Recent Videos</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                {[1, 2, 3].map((i) => <SkeletonVideoCard key={i} />)}
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle>Recent Jobs</CardTitle>
            </CardHeader>
            <CardContent>
              <SkeletonTable rows={5} />
            </CardContent>
          </Card>
        </div>
      </div>
    );
  }

  // Stats
  const stats = [
    { label: 'Total Videos', value: videos.length, icon: Video, color: 'text-blue-400' },
    { label: 'Generated Clips', value: jobs.filter(j => j.type === 'render' && j.status === 'completed').length, icon: ClipboardCheck, color: 'text-green-400' },
    { label: 'Pending Review', value: jobs.filter(j => j.status === 'running' || j.status === 'queued').length, icon: Sparkles, color: 'text-yellow-400' },
    { label: 'Exported', value: jobs.filter(j => j.type === 'export' && j.status === 'completed').length, icon: Download, color: 'text-purple-400' },
  ];

  const recentVideos = videos.slice(0, 5);
  const recentJobs = jobs.slice(0, 10);

  return (
    <div className="page-content animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="page-title">Dashboard</h1>
          <p className="page-subtitle">Overview of your video processing pipeline</p>
        </div>
        <Button onClick={() => setImportModalOpen(true)} className="gap-2">
          <Plus className="w-4 h-4" />
          Import Video
        </Button>
      </div>

      {/* System Status Bar */}
      <Card variant="hover" className="mb-6">
        <CardContent className="py-4">
          <div className="flex flex-wrap items-center gap-6">
            <div className={clsx('flex items-center gap-2', health?.backend === 'online' ? 'text-success' : 'text-destructive')}>
              <span className={clsx('status-dot', health?.backend === 'online' ? 'status-online' : 'status-offline')} />
              <span className="text-sm font-medium">Backend: {health?.backend === 'online' ? 'Online' : 'Offline'}</span>
            </div>
            <div className={clsx('flex items-center gap-2', health?.database === 'connected' ? 'text-success' : 'text-destructive')}>
              <span className={clsx('status-dot', health?.database === 'connected' ? 'status-online' : 'status-offline')} />
              <span className="text-sm font-medium">Database: {health?.database === 'connected' ? 'Connected' : 'Disconnected'}</span>
            </div>
            <div className={clsx('flex items-center gap-2', health?.ffmpeg?.available ? 'text-success' : 'text-warning')}>
              <span className={clsx('status-dot', health?.ffmpeg?.available ? 'status-online' : 'status-warning')} />
              <span className="text-sm font-medium">FFmpeg: {health?.ffmpeg?.available ? `Detected (${health.ffmpeg.version})` : 'Not Found'}</span>
            </div>
            <div className={clsx('flex items-center gap-2', health?.cloudAI?.configured ? 'text-success' : 'text-warning')}>
              <span className={clsx('status-dot', health?.cloudAI?.configured ? 'status-online' : 'status-warning')} />
              <span className="text-sm font-medium">Cloud AI: {health?.cloudAI?.configured ? `Configured (${health.cloudAI.provider})` : 'Not Configured'}</span>
            </div>
            {!health?.cloudAI?.configured && (
              <Link to="/settings?tab=ai">
                <Button variant="ghost" size="sm">
                  <Settings className="w-4 h-4 mr-1" />
                  Configure
                </Button>
              </Link>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        {stats.map((stat) => (
          <Card key={stat.label} variant="hover" className="relative overflow-hidden">
            <div className="absolute top-0 right-0 w-24 h-24 bg-gradient-to-bl from-accent/10 to-transparent rounded-full blur-2xl" />
            <CardContent className="relative">
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-foreground-muted text-sm">{stat.label}</p>
                  <p className="text-3xl font-bold text-foreground mt-1">{stat.value}</p>
                </div>
                <div className={clsx('w-12 h-12 rounded-xl flex items-center justify-center', stat.color)}>
                  <stat.icon className="w-6 h-6" />
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Main Content */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Videos */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Recent Videos</CardTitle>
              <CardDescription>Imported videos ready for clip generation</CardDescription>
            </div>
            <Link to="/library">
              <Button variant="ghost" size="sm">
                View all <ChevronRight className="w-4 h-4" />
              </Button>
            </Link>
          </CardHeader>
          <CardContent>
            {recentVideos.length === 0 ? (
              <div className="empty-state">
                <Video className="empty-state-icon w-12 h-12" />
                <p className="empty-state-title">No videos yet</p>
                <p className="empty-state-description">Import your first video to start generating clips</p>
                <Button onClick={() => setImportModalOpen(true)} className="mt-4">
                  <Plus className="w-4 h-4" />
                  Import Video
                </Button>
              </div>
            ) : (
              <div className="space-y-3">
                {recentVideos.map((video) => (
                  <div key={video.id} className="flex items-center gap-4 p-3 bg-background-tertiary/50 rounded-lg hover:bg-background-hover transition-colors">
                    <div className="w-16 h-9 bg-background-secondary rounded-lg flex items-center justify-center flex-shrink-0">
                      <FileVideo className="w-5 h-5 text-foreground-muted" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-foreground truncate">{video.title}</p>
                      <div className="flex items-center gap-3 text-sm text-foreground-muted mt-1">
                        <span>{formatDuration(video.duration)}</span>
                        <span>{formatFileSize(video.fileSize)}</span>
                        <Badge variant="neutral" className="text-xs">{video.sourceType}</Badge>
                        {getStatusBadge(video.status)}
                      </div>
                    </div>
                    <Dropdown
                      trigger={<button className="p-1.5 rounded-lg text-foreground-muted hover:text-foreground hover:bg-background-secondary transition-colors"><MoreVertical className="w-5 h-5" /></button>}
                      items={[
                        { label: 'Generate Clips', icon: <Sparkles className="w-4 h-4" />, onClick: () => {} },
                        { label: 'View Details', icon: <ExternalLink className="w-4 h-4" />, onClick: () => {} },
                        { divider: true },
                        { label: 'Delete', icon: <Trash2 className="w-4 h-4" />, onClick: () => handleDeleteVideo(video.id), destructive: true },
                      ]}
                    />
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Recent Jobs */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Recent Jobs</CardTitle>
              <CardDescription>Processing queue and job history</CardDescription>
            </div>
            <Link to="/projects">
              <Button variant="ghost" size="sm">
                View all <ChevronRight className="w-4 h-4" />
              </Button>
            </Link>
          </CardHeader>
          <CardContent>
            {recentJobs.length === 0 ? (
              <div className="empty-state">
                <ClipboardCheck className="empty-state-icon w-12 h-12" />
                <p className="empty-state-title">No jobs yet</p>
                <p className="empty-state-description">Import a video to start processing</p>
              </div>
            ) : (
              <div className="space-y-3">
                {recentJobs.map((job) => (
                  <div key={job.id} className="p-3 bg-background-tertiary/50 rounded-lg">
                    <div className="flex items-start justify-between gap-4">
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2">
                          <p className="font-medium text-foreground truncate">{job.videoTitle}</p>
                          {getJobStatusBadge(job.status)}
                        </div>
                        <p className="text-sm text-foreground-muted mt-1">{job.type.replace('_', ' ')} • {job.currentStage || 'Waiting...'}</p>
                        {(job.status === 'running' || job.status === 'queued') && (
                          <Progress value={job.progress} className="mt-2" size="sm" />
                        )}
                        {job.error && (
                          <p className="text-sm text-destructive mt-1">{job.error}</p>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Import Modal */}
      <Modal
        isOpen={importModalOpen}
        onClose={() => { setImportModalOpen(false); setImportUrl(''); setImportFile(null); }}
        title="Import Video"
        description="Add a video from YouTube, Twitch, or your local files"
        size="md"
      >
        <div className="space-y-4">
          <div className="tabs" role="tablist">
            <button
              role="tab"
              aria-selected={importType === 'url'}
              onClick={() => setImportType('url')}
              className={clsx('tab', importType === 'url' && 'tab-active')}
            >
              URL (YouTube/Twitch)
            </button>
            <button
              role="tab"
              aria-selected={importType === 'file'}
              onClick={() => setImportType('file')}
              className={clsx('tab', importType === 'file' && 'tab-active')}
            >
              Local File
            </button>
          </div>

          {importType === 'url' && (
            <form onSubmit={handleImportUrl} className="space-y-4">
              <Input
                label="Video URL"
                placeholder="https://youtube.com/watch?v=... or https://twitch.tv/videos/..."
                value={importUrl}
                onChange={(e) => setImportUrl(e.target.value)}
                required
              />
              <div className="flex justify-end gap-2">
                <Button type="button" variant="secondary" onClick={() => setImportModalOpen(false)}>Cancel</Button>
                <Button type="submit" loading={importing}>Import Video</Button>
              </div>
            </form>
          )}

          {importType === 'file' && (
            <form onSubmit={handleImportFile} className="space-y-4">
              <div className="border-2 border-dashed border-border rounded-xl p-8 text-center hover:border-accent transition-colors">
                <input
                  type="file"
                  accept="video/*"
                  onChange={handleFileSelect}
                  className="hidden"
                  id="file-upload"
                  disabled={importing}
                />
                <label htmlFor="file-upload" className="cursor-pointer">
                  <Upload className="w-10 h-10 mx-auto text-foreground-muted mb-2" />
                  <p className="text-foreground-muted">Click or drag video file here</p>
                  <p className="text-xs text-foreground-subtle mt-1">MP4, MOV, MKV, WebM (max 10GB)</p>
                </label>
              </div>
              {importFile && (
                <div className="flex items-center justify-between p-3 bg-background-tertiary rounded-lg">
                  <div className="flex items-center gap-3">
                    <FileVideo className="w-6 h-6 text-accent" />
                    <div>
                      <p className="font-medium text-foreground truncate max-w-xs">{importFile.name}</p>
                      <p className="text-sm text-foreground-muted">{formatFileSize(importFile.size)}</p>
                    </div>
                  </div>
                </div>
              )}
              <div className="flex justify-end gap-2">
                <Button type="button" variant="secondary" onClick={() => { setImportModalOpen(false); setImportFile(null); }}>Cancel</Button>
                <Button type="submit" loading={importing} disabled={!importFile}>Import Video</Button>
              </div>
            </form>
          )}
        </div>
      </Modal>
    </div>
  );
}

import React from 'react';