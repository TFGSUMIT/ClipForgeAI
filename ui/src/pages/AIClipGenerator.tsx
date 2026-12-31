import React, { useState, useEffect } from 'react';
import { Sparkles, Video, Settings, Loader2, ChevronRight, Play, Pause, RefreshCw, Trash2, MoreVertical, Download, Edit2, Check, X } from 'lucide-react';
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter, Button, Badge, Progress, Dropdown, Modal, Select, Input, Textarea, Skeleton, SkeletonVideoCard } from '@components/ui';
import { useApi } from '@hooks/useApi';
import { useStore } from '@store/useStore';
import clsx from 'clsx';

interface ClipCandidate {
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

interface VideoItem {
  id: string;
  title: string;
  duration: number;
  status: string;
}

export function AIClipGenerator() {
  const { getVideos, generateClips, getClips, renderClip, deleteClip } = useApi();
  const { addNotification } = useStore();
  
  const [videos, setVideos] = useState<VideoItem[]>([]);
  const [clips, setClips] = useState<ClipCandidate[]>([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [selectedVideoId, setSelectedVideoId] = useState<string>('');
  const [clipDuration, setClipDuration] = useState(45);
  const [minScore, setMinScore] = useState(60);
  const [focus, setFocus] = useState('');
  const [showAdvanced, setShowAdvanced] = useState(false);

  const fetchVideos = async () => {
    try {
      const data = await getVideos();
      setVideos(data.filter(v => v.status === 'completed'));
    } catch (error) {
      console.error('Failed to fetch videos:', error);
      addNotification({ type: 'error', message: 'Failed to load videos' });
    } finally {
      setLoading(false);
    }
  };

  const fetchClips = async (videoId: string) => {
    try {
      const data = await getClips(videoId);
      setClips(data);
    } catch (error) {
      console.error('Failed to fetch clips:', error);
      addNotification({ type: 'error', message: 'Failed to load clips' });
    }
  };

  useEffect(() => {
    fetchVideos();
  }, []);

  useEffect(() => {
    if (selectedVideoId) {
      fetchClips(selectedVideoId);
    } else {
      setClips([]);
    }
  }, [selectedVideoId]);

  const handleGenerate = async () => {
    if (!selectedVideoId) return;
    
    setGenerating(true);
    try {
      await generateClips(selectedVideoId, {
        duration: clipDuration,
        minScore,
        focus: focus || undefined,
      });
      addNotification({ type: 'success', message: 'Clip generation started' });
      fetchClips(selectedVideoId);
    } catch (error) {
      addNotification({ type: 'error', message: 'Failed to start clip generation' });
    } finally {
      setGenerating(false);
    }
  };

  const handleRenderClip = async (clipId: string) => {
    try {
      await renderClip(clipId);
      addNotification({ type: 'success', message: 'Rendering started' });
      fetchClips(selectedVideoId);
    } catch (error) {
      addNotification({ type: 'error', message: 'Failed to start rendering' });
    }
  };

  const handleDeleteClip = async (clipId: string) => {
    if (!confirm('Delete this clip candidate?')) return;
    try {
      await deleteClip(clipId);
      addNotification({ type: 'success', message: 'Clip deleted' });
      fetchClips(selectedVideoId);
    } catch (error) {
      addNotification({ type: 'error', message: 'Failed to delete clip' });
    }
  };

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  const getScoreColor = (score: number) => {
    if (score >= 80) return 'text-success';
    if (score >= 60) return 'text-warning';
    return 'text-destructive';
  };

  if (loading) {
    return (
      <div className="page-content animate-fade-in">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="page-title">AI Clip Generator</h1>
            <p className="page-subtitle">Generate viral clips from your videos using AI</p>
          </div>
        </div>
        <Card>
          <CardHeader>
            <CardTitle>Select Video</CardTitle>
            <CardDescription>Choose a transcribed video to generate clips from</CardDescription>
          </CardHeader>
          <CardContent>
            <Skeleton className="h-48 w-full" />
          </CardContent>
        </Card>
      </div>
    );
  }

  const selectedVideo = videos.find(v => v.id === selectedVideoId);

  return (
    <div className="page-content animate-fade-in">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="page-title">AI Clip Generator</h1>
          <p className="page-subtitle">Generate viral clips from your videos using AI</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Panel - Video Selection & Settings */}
        <div className="lg:col-span-1 space-y-6">
          {/* Video Selection */}
          <Card>
            <CardHeader>
              <CardTitle>Select Video</CardTitle>
              <CardDescription>Choose a transcribed video to generate clips from</CardDescription>
            </CardHeader>
            <CardContent>
              <Select
                value={selectedVideoId}
                onChange={setSelectedVideoId}
                placeholder="Select a video..."
                options={videos.map(v => ({ value: v.id, label: v.title }))}
                className="mb-4"
              />
              
              {selectedVideo && (
                <div className="p-4 bg-background-tertiary/50 rounded-lg space-y-3">
                  <div className="flex items-center gap-4">
                    <Video className="w-12 h-12 text-accent bg-background-secondary p-2 rounded-lg" />
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-foreground truncate">{selectedVideo.title}</p>
                      <p className="text-sm text-foreground-muted">Duration: {Math.floor(selectedVideo.duration / 60)} min</p>
                    </div>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Generation Settings */}
          <Card>
            <CardHeader>
              <CardTitle>Generation Settings</CardTitle>
              <CardDescription>Configure how AI generates clips</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <label className="label">Target Duration</label>
                <div className="flex items-center gap-3">
                  <input
                    type="range"
                    min="15"
                    max="90"
                    step="5"
                    value={clipDuration}
                    onChange={(e) => setClipDuration(Number(e.target.value))}
                    className="flex-1 h-2 bg-background-tertiary rounded-lg appearance-none accent-accent"
                  />
                  <span className="text-sm font-mono text-foreground-muted w-16">{clipDuration}s</span>
                </div>
                <p className="text-xs text-foreground-subtle mt-1">Recommended: 30-60 seconds for Shorts/Reels/TikTok</p>
              </div>

              <div>
                <label className="label">Minimum Score</label>
                <div className="flex items-center gap-3">
                  <input
                    type="range"
                    min="30"
                    max="90"
                    step="5"
                    value={minScore}
                    onChange={(e) => setMinScore(Number(e.target.value))}
                    className="flex-1 h-2 bg-background-tertiary rounded-lg appearance-none accent-accent"
                  />
                  <span className="text-sm font-mono text-foreground-muted w-16">{minScore}</span>
                </div>
                <p className="text-xs text-foreground-subtle mt=1">Clips below this score won't be generated</p>
              </div>

              <div>
                <label className="label">Focus (Optional)</label>
                <Textarea
                  placeholder="e.g., 'funny moments', 'educational content', 'controversial opinions'..."
                  value={focus}
                  onChange={(e) => setFocus(e.target.value)}
                  rows={2}
                />
                <p className="text-xs text-foreground-subtle mt-1">Guide AI to look for specific types of content</p>
              </div>

              <Button 
                onClick={handleGenerate} 
                disabled={!selectedVideoId || generating}
                loading={generating}
                className="w-full"
                size="lg"
              >
                <Sparkles className="w-4 h-4" />
                {generating ? 'Generating...' : 'Generate Clips'}
              </Button>
            </CardContent>
          </Card>
        </div>

        {/* Right Panel - Generated Clips */}
        <div className="lg:col-span-2 space-y-6">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle>Generated Clips</CardTitle>
                <CardDescription>{clips.length} clip candidates from {selectedVideo?.title || 'selected video'}</CardDescription>
              </div>
              {clips.length > 0 && (
                <Button variant="ghost" size="sm" onClick={() => {}}>
                  <Download className="w-4 h-4 mr-1" />
                  Export All
                </Button>
              )}
            </CardHeader>
            <CardContent>
              {clips.length === 0 ? (
                <div className="empty-state py-12">
                  <Sparkles className="empty-state-icon w-12 h-12" />
                  <p className="empty-state-title">No clips generated yet</p>
                  <p className="empty-state-description">Select a video and click "Generate Clips" to start</p>
                </div>
              ) : (
                <div className="space-y-4">
                  {clips.map((clip) => (
                    <div key={clip.id} className="border border-border rounded-xl overflow-hidden bg-background-secondary">
                      <div className="p-4">
                        <div className="flex items-start justify-between gap-4">
                          <div className="flex-1 min-w-0">
                            <div className="flex items-center gap-3 mb-2">
                              <Badge variant={clip.score >= 80 ? 'success' : clip.score >= 60 ? 'warning' : 'destructive'}>
                                Score: {clip.score}
                              </Badge>
                              <Badge variant="info">{clip.category}</Badge>
                              <Badge variant="neutral">{formatTime(clip.duration)}</Badge>
                              <span className={clsx('text-sm font-mono', getScoreColor(clip.score))}>
                                {formatTime(clip.startTime)} - {formatTime(clip.endTime)}
                              </span>
                            </div>
                            <h3 className="font-semibold text-foreground mb-1">{clip.title}</h3>
                            <p className="text-sm text-foreground-muted mb-2">{clip.hook}</p>
                            <p className="text-xs text-foreground-subtle">{clip.reason}</p>
                          </div>
                          
                          <div className="flex items-center gap-2">
                            {clip.status === 'candidate' && (
                              <>
                                <Button variant="secondary" size="sm" onClick={() => handleRenderClip(clip.id)}>
                                  <Play className="w-4 h-4" /> Render
                                </Button>
                                <Button variant="ghost" size="sm" onClick={() => handleDeleteClip(clip.id)}>
                                  <Trash2 className="w-4 h-4" />
                                </Button>
                              </>
                            )}
                            {clip.status === 'rendering' && (
                              <Button variant="secondary" size="sm" disabled>
                                <Loader2 className="w-4 h-4 animate-spin" /> Rendering...
                              </Button>
                            )}
                            {clip.status === 'rendered' && (
                              <>
                                <Button variant="primary" size="sm">
                                  <Download className="w-4 h-4" /> Download
                                </Button>
                                <Button variant="ghost" size="sm">
                                  <Edit2 className="w-4 h-4" /> Edit
                                </Button>
                              </>
                            )}
                            {clip.status === 'failed' && (
                              <>
                                <Badge variant="destructive">Failed</Badge>
                                <Button variant="ghost" size="sm" onClick={() => handleRenderClip(clip.id)}>
                                  <RefreshCw className="w-4 h-4" /> Retry
                                </Button>
                              </>
                            )}
                          </div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}