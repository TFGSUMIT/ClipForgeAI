import { ClipboardCheck, Video, Check, X, Edit2, Download, MoreVertical, Play, Pause, Volume2, VolumeX, RotateCcw, Trash2, ChevronLeft, ChevronRight, Expand, Shrink } from 'lucide-react';
import { useState, useRef, useEffect } from 'react';
import { Card, CardHeader, CardTitle, CardDescription, CardContent, Button, Badge, Progress, Dropdown, Modal, Input, Textarea, Select } from '@components/ui';
import { useApi } from '@hooks/useApi';
import { useStore } from '@store/useStore';
import clsx from 'clsx';

interface Clip {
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

export function ClipReview() {
  const { getClipsForReview, approveClip, rejectClip, updateClip, renderClip } = useApi();
  const { addNotification } = useStore();
  
  const [clips, setClips] = useState<Clip[]>([]);
  const [loading, setLoading] = useState(true);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [filterStatus, setFilterStatus] = useState<'all' | 'pending' | 'approved' | 'rejected' | 'rendered'>('all');
  const [editingClip, setEditingClip] = useState<Clip | null>(null);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const [playing, setPlaying] = useState(false);
  const [muted, setMuted] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);

  const fetchClips = async () => {
    try {
      const data = await getClipsForReview();
      setClips(data);
      setCurrentIndex(0);
    } catch (error) {
      console.error('Failed to fetch clips:', error);
      addNotification({ type: 'error', message: 'Failed to load clips' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchClips();
  }, []);

  const filteredClips = clips.filter(c => 
    filterStatus === 'all' || c.status === filterStatus
  );

  const currentClip = filteredClips[currentIndex];

  const handleApprove = async (clipId: string) => {
    try {
      await approveClip(clipId);
      addNotification({ type: 'success', message: 'Clip approved' });
      fetchClips();
    } catch (error) {
      addNotification({ type: 'error', message: 'Failed to approve clip' });
    }
  };

  const handleReject = async (clipId: string) => {
    try {
      await rejectClip(clipId);
      addNotification({ type: 'success', message: 'Clip rejected' });
      fetchClips();
    } catch (error) {
      addNotification({ type: 'error', message: 'Failed to reject clip' });
    }
  };

  const handleSaveEdit = async () => {
    if (!editingClip) return;
    try {
      await updateClip(editingClip.id, {
        title: editingClip.title,
        startTime: editingClip.startTime,
        endTime: editingClip.endTime,
      });
      addNotification({ type: 'success', message: 'Clip updated' });
      setEditingClip(null);
      fetchClips();
    } catch (error) {
      addNotification({ type: 'error', message: 'Failed to update clip' });
    }
  };

  const handleRender = async (clipId: string) => {
    try {
      await renderClip(clipId);
      addNotification({ type: 'success', message: 'Rendering started' });
      fetchClips();
    } catch (error) {
      addNotification({ type: 'error', message: 'Failed to start rendering' });
    }
  };

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  const getStatusBadge = (status: Clip['status']) => {
    switch (status) {
      case 'approved': return <Badge variant="success">Approved</Badge>;
      case 'rejected': return <Badge variant="destructive">Rejected</Badge>;
      case 'rendered': return <Badge variant="info">Rendered</Badge>;
      case 'pending': return <Badge variant="warning">Pending Review</Badge>;
    }
  };

  const handleVideoLoad = () => {
    if (videoRef.current) {
      setDuration(videoRef.current.duration);
    }
  };

  const handleTimeUpdate = () => {
    if (videoRef.current) {
      setCurrentTime(videoRef.current.currentTime);
    }
  };

  const togglePlay = () => {
    if (videoRef.current) {
      if (playing) {
        videoRef.current.pause();
      } else {
        videoRef.current.play();
      }
      setPlaying(!playing);
    }
  };

  const handleSeek = (time: number) => {
    if (videoRef.current) {
      videoRef.current.currentTime = time;
      setCurrentTime(time);
    }
  };

  const handleVolumeToggle = () => {
    if (videoRef.current) {
      videoRef.current.muted = !muted;
      setMuted(!muted);
    }
  };

  const nextClip = () => {
    if (currentIndex < filteredClips.length - 1) {
      setCurrentIndex(i => i + 1);
      setPlaying(false);
    }
  };

  const prevClip = () => {
    if (currentIndex > 0) {
      setCurrentIndex(i => i - 1);
      setPlaying(false);
    }
  };

  if (loading) {
    return (
      <div className="page-content animate-fade-in">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="page-title">Clip Review</h1>
            <p className="page-subtitle">Review and approve generated clips</p>
          </div>
        </div>
        <Card>
          <CardContent className="py-12">
            <div className="empty-state">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-accent mx-auto mb-4" />
              <p>Loading clips...</p>
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  if (filteredClips.length === 0) {
    return (
      <div className="page-content animate-fade-in">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="page-title">Clip Review</h1>
            <p className="page-subtitle">Review and approve generated clips</p>
          </div>
        </div>
        <Card>
          <CardContent className="py-12">
            <div className="empty-state">
              <ClipboardCheck className="empty-state-icon w-12 h-12" />
              <p className="empty-state-title">No clips to review</p>
              <p className="empty-state-description">
                {clips.length === 0 ? 'Generate clips from the AI Clip Generator first' : 'All clips have been reviewed'}
              </p>
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="page-content animate-fade-in">
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="page-title">Clip Review</h1>
          <p className="page-subtitle">Review and approve generated clips</p>
        </div>
        <div className="flex items-center gap-4">
          <Select
            value={filterStatus}
            onChange={setFilterStatus}
            options={[
              { value: 'all', label: 'All' },
              { value: 'pending', label: 'Pending' },
              { value: 'approved', label: 'Approved' },
              { value: 'rejected', label: 'Rejected' },
              { value: 'rendered', label: 'Rendered' },
            ]}
            className="w-40"
          />
          <span className="text-sm text-foreground-muted">
            {currentIndex + 1} / {filteredClips.length}
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Video Player - Main */}
        <div className="lg:col-span-2 space-y-6">
          {/* Video Player */}
          <Card className="overflow-hidden">
            <div className="aspect-video bg-black relative">
              {currentClip?.filePath ? (
                <video
                  ref={videoRef}
                  src={currentClip.filePath}
                  className="w-full h-full object-contain"
                  onLoadedMetadata={handleVideoLoad}
                  onTimeUpdate={handleTimeUpdate}
                  onEnded={() => setPlaying(false)}
                />
              ) : (
                <div className="w-full h-full flex items-center justify-center text-foreground-muted">
                  <Video className="w-16 h-16" />
                  <p>No video file available</p>
                </div>
              )}
              
              {/* Progress Bar Overlay */}
              <div className="absolute bottom-0 left-0 right-0 p-2 bg-gradient-to-t from-black/80 to-transparent">
                <div className="flex items-center gap-2">
                  <span className="text-xs text-white font-mono">{formatTime(currentTime)}</span>
                  <div className="flex-1 h-1 bg-white/20 rounded-full cursor-pointer relative" 
                    onClick={(e) => {
                      const rect = e.currentTarget.getBoundingClientRect();
                      const percent = (e.clientX - rect.left) / rect.width;
                      handleSeek(percent * duration);
                    }}>
                    <div 
                      className="h-full bg-accent rounded-full transition-all duration-50" 
                      style={{ width: `${duration > 0 ? (currentTime / duration) * 100 : 0}%` }}
                    />
                  </div>
                  <span className="text-xs text-white font-mono">{formatTime(duration)}</span>
                </div>
              </div>
            </div>
            
            {/* Controls */}
            <div className="p-4 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Button variant="ghost" size="sm" onClick={prevClip} disabled={currentIndex === 0}>
                  <ChevronLeft className="w-4 h-4" />
                </Button>
                <Button variant="ghost" size="sm" onClick={togglePlay}>
                  {playing ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
                </Button>
                <Button variant="ghost" size="sm" onClick={nextClip} disabled={currentIndex === filteredClips.length - 1}>
                  <ChevronRight className="w-4 h-4" />
                </Button>
                <Button variant="ghost" size="sm" onClick={handleVolumeToggle}>
                  {muted ? <VolumeX className="w-4 h-4" /> : <Volume2 className="w-4 h-4" />}
                </Button>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-sm text-foreground-muted">{currentClip?.videoTitle}</span>
              </div>
            </div>
          </Card>

          {/* Clip Details & Actions */}
          <Card>
            <CardContent className="space-y-4">
              <div className="flex items-start justify-between gap-4">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-2">
                    <Badge variant={currentClip.score >= 80 ? 'success' : currentClip.score >= 60 ? 'warning' : 'destructive'}>
                      Score: {currentClip.score}
                    </Badge>
                    <Badge variant="info">{currentClip.category}</Badge>
                    <Badge variant="neutral">{formatTime(currentClip.duration)}</Badge>
                    {getStatusBadge(currentClip.status)}
                  </div>
                  <h2 className="text-xl font-semibold text-foreground mb-2">{currentClip.title}</h2>
                  <p className="text-foreground-muted">{currentClip.hook}</p>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="label">Title</label>
                  <Input
                    value={currentClip.title}
                    onChange={(e) => setEditingClip({ ...currentClip, title: e.target.value })}
                    placeholder="Clip title"
                  />
                </div>
                <div>
                  <label className="label">Category</label>
                  <Select
                    value={currentClip.category}
                    onChange={(v) => setEditingClip({ ...currentClip, category: v })}
                    options={[
                      { value: 'highlight', label: 'Highlight' },
                      { value: 'educational', label: 'Educational' },
                      { value: 'funny', label: 'Funny' },
                      { value: 'storytelling', label: 'Storytelling' },
                      { value: 'controversial', label: 'Controversial' },
                      { value: 'insight', label: 'Insight' },
                    ]}
                  />
                </div>
              </div>

              <div>
                <label className="label">Description</label>
                <Textarea
                  value={currentClip.description}
                  onChange={(e) => setEditingClip({ ...currentClip, description: e.target.value })}
                  rows={3}
                  placeholder="Clip description for export metadata"
                />
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="label">Start Time (seconds)</label>
                  <Input
                    type="number"
                    step="0.1"
                    value={currentClip.startTime}
                    onChange={(e) => setEditingClip({ ...currentClip, startTime: parseFloat(e.target.value) })}
                  />
                </div>
                <div>
                  <label className="label">End Time (seconds)</label>
                  <Input
                    type="number"
                    step="0.1"
                    value={currentClip.endTime}
                    onChange={(e) => setEditingClip({ ...currentClip, endTime: parseFloat(e.target.value) })}
                  />
                </div>
              </div>

              <div className="flex items-center gap-2 pt-4 border-t border-border">
                {currentClip.status === 'pending' && (
                  <>
                    <Button variant="success" onClick={() => handleApprove(currentClip.id)} className="flex-1">
                      <Check className="w-4 h-4" /> Approve
                    </Button>
                    <Button variant="destructive" onClick={() => handleReject(currentClip.id)} className="flex-1">
                      <X className="w-4 h-4" /> Reject
                    </Button>
                  </>
                )}
                {currentClip.status === 'approved' && (
                  <Button onClick={() => handleRender(currentClip.id)} className="flex-1">
                    <RotateCcw className="w-4 h-4" /> Render Clip
                  </Button>
                )}
                {currentClip.status === 'rendered' && (
                  <>
                    <Button variant="primary" className="flex-1">
                      <Download className="w-4 h-4" /> Download
                    </Button>
                    <Button variant="ghost" onClick={() => setEditingClip(currentClip)}>
                      <Edit2 className="w-4 h-4" /> Edit
                    </Button>
                  </>
                )}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Sidebar - Clip List */}
        <div className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Clip Queue</CardTitle>
              <CardDescription>{filteredClips.length} clips</CardDescription>
            </CardHeader>
            <CardContent className="p-0 max-h-[600px] overflow-y-auto">
              <div className="divide-y divide-border">
                {filteredClips.map((clip, index) => (
                  <button
                    key={clip.id}
                    onClick={() => setCurrentIndex(index)}
                    className={clsx(
                      'w-full p-3 text-left hover:bg-background-hover transition-colors',
                      index === currentIndex && 'bg-background-hover border-l-2 border-accent'
                    )}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex-1 min-w-0">
                        <p className="font-medium text-foreground truncate">{clip.title}</p>
                        <div className="flex items-center gap-2 text-xs text-foreground-muted mt-1">
                          <span>{formatTime(clip.startTime)} - {formatTime(clip.endTime)}</span>
                          <Badge variant={clip.score >= 80 ? 'success' : clip.score >= 60 ? 'warning' : 'destructive'} className="text-[10px]">
                            {clip.score}
                          </Badge>
                          {getStatusBadge(clip.status)}
                        </div>
                      </div>
                    </div>
                  </button>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}