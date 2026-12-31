import React, { useState, useEffect } from 'react';
import { Video, Search, Filter, MoreVertical, Trash2, Sparkles, ExternalLink, Download, Clock, CheckCircle } from 'lucide-react';
import { Card, CardHeader, CardTitle, CardContent, Button, Badge, Progress, Dropdown, Skeleton, SkeletonVideoCard, Select, Modal, Input } from '@components/ui';
import { useApi } from '@hooks/useApi';
import { useStore } from '@store/useStore';
import clsx from 'clsx';

interface VideoItem {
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

export function VideoLibrary() {
  const { getVideos, deleteVideo } = useApi();
  const { addNotification } = useStore();
  
  const [videos, setVideos] = useState<VideoItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<'all' | 'pending' | 'processing' | 'completed' | 'failed'>('all');
  const [sourceFilter, setSourceFilter] = useState<'all' | 'local' | 'youtube' | 'twitch' | 'kick'>('all');
  const [selectedVideo, setSelectedVideo] = useState<VideoItem | null>(null);
  const [deleteConfirmOpen, setDeleteConfirmOpen] = useState(false);

  const fetchVideos = async () => {
    try {
      const data = await getVideos();
      setVideos(data);
    } catch (error) {
      console.error('Failed to fetch videos:', error);
      addNotification({ type: 'error', message: 'Failed to load videos' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchVideos();
  }, []);

  const handleDelete = async () => {
    if (!selectedVideo) return;
    
    try {
      await deleteVideo(selectedVideo.id);
      addNotification({ type: 'success', message: 'Video deleted' });
      fetchVideos();
    } catch (error) {
      addNotification({ type: 'error', message: 'Failed to delete video' });
    } finally {
      setDeleteConfirmOpen(false);
      setSelectedVideo(null);
    }
  };

  const filteredVideos = videos.filter(v => {
    const matchesSearch = v.title.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesStatus = statusFilter === 'all' || v.status === statusFilter;
    const matchesSource = sourceFilter === 'all' || v.sourceType === sourceFilter;
    return matchesSearch && matchesStatus && matchesSource;
  });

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
      case 'completed': return <Badge variant="success">Completed</Badge>;
      case 'processing': return <Badge variant="warning">Processing</Badge>;
      case 'pending': return <Badge variant="info">Pending</Badge>;
      case 'failed': return <Badge variant="destructive">Failed</Badge>;
    }
  };

  const getSourceBadge = (source: VideoItem['sourceType']) => {
    const variants = { local: 'neutral', youtube: 'info', twitch: 'info', kick: 'info' };
    return <Badge variant={variants[source] as any}>{source.charAt(0).toUpperCase() + source.slice(1)}</Badge>;
  };

  if (loading) {
    return (
      <div className="page-content animate-fade-in">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="page-title">Video Library</h1>
            <p className="page-subtitle">All your imported videos</p>
          </div>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {[1, 2, 3, 4, 5, 6].map((i) => <SkeletonVideoCard key={i} />)}
        </div>
      </div>
    );
  }

  return (
    <div className="page-content animate-fade-in">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="page-title">Video Library</h1>
          <p className="page-subtitle">All your imported videos</p>
        </div>
      </div>

      {/* Search and Filters */}
      <Card className="mb-6">
        <CardContent className="py-4">
          <div className="flex flex-col sm:flex-row gap-4">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-foreground-subtle" />
              <input
                type="text"
                placeholder="Search videos..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="input pl-10"
              />
            </div>
            <Select
              value={statusFilter}
              onChange={setStatusFilter}
              options={[
                { value: 'all', label: 'All Status' },
                { value: 'completed', label: 'Completed' },
                { value: 'processing', label: 'Processing' },
                { value: 'pending', label: 'Pending' },
                { value: 'failed', label: 'Failed' },
              ]}
              className="w-full sm:w-40"
            />
            <Select
              value={sourceFilter}
              onChange={setSourceFilter}
              options={[
                { value: 'all', label: 'All Sources' },
                { value: 'local', label: 'Local Files' },
                { value: 'youtube', label: 'YouTube' },
                { value: 'twitch', label: 'Twitch' },
                { value: 'kick', label: 'Kick' },
              ]}
              className="w-full sm:w-40"
            />
          </div>
        </CardContent>
      </Card>

      {/* Video Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {filteredVideos.length === 0 ? (
          <div className="col-span-full empty-state">
            <Video className="empty-state-icon w-12 h-12" />
            <p className="empty-state-title">No videos found</p>
            <p className="empty-state-description">
              {videos.length === 0 ? 'Import your first video from the Dashboard' : 'Try adjusting your search or filters'}
            </p>
          </div>
        ) : (
          filteredVideos.map((video) => (
            <Card key={video.id} variant="hover" className="overflow-hidden flex flex-col">
              {/* Thumbnail placeholder */}
              <div className="aspect-video bg-background-tertiary relative overflow-hidden">
                {video.thumbnail ? (
                  <img src={video.thumbnail} alt="" className="w-full h-full object-cover" />
                ) : (
                  <Video className="w-12 h-12 text-foreground-muted mx-auto my-auto" />
                )}
                <div className="absolute bottom-2 right-2">
                  <Badge variant="neutral" className="text-xs">{formatDuration(video.duration)}</Badge>
                </div>
                {video.status === 'processing' && (
                  <div className="absolute inset-0 bg-black/50 flex items-center justify-center">
                    <div className="text-center">
                      <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-accent mx-auto mb-2" />
                      <p className="text-sm text-white">Processing...</p>
                    </div>
                  </div>
                )}
              </div>
              <CardContent className="p-4 flex-1 flex flex-col">
                <div className="flex items-start justify-between gap-2 mb-2">
                  <h3 className="font-medium text-foreground truncate flex-1">{video.title}</h3>
                  <Dropdown
                    trigger={<button className="p-1 rounded-lg text-foreground-muted hover:text-foreground hover:bg-background-secondary transition-colors"><MoreVertical className="w-4 h-4" /></button>}
                    items={[
                      { label: 'Generate Clips', icon: <Sparkles className="w-4 h-4" />, onClick: () => {} },
                      { label: 'View Details', icon: <ExternalLink className="w-4 h-4" />, onClick: () => {} },
                      { label: 'Download', icon: <Download className="w-4 h-4" />, onClick: () => {} },
                      { divider: true },
                      { label: 'Delete', icon: <Trash2 className="w-4 h-4" />, onClick: () => { setSelectedVideo(video); setDeleteConfirmOpen(true); }, destructive: true },
                    ]}
                  />
                </div>
                <div className="flex flex-wrap items-center gap-2 text-sm text-foreground-muted mb-3">
                  {getSourceBadge(video.sourceType)}
                  {getStatusBadge(video.status)}
                  {video.channelName && <span>{video.channelName}</span>}
                </div>
                <div className="flex items-center gap-4 text-xs text-foreground-subtle mt-auto pt-3 border-t border-border/50">
                  <span className="flex items-center gap-1"><Clock className="w-3 h-3" /> {formatFileSize(video.fileSize)}</span>
                  <span>{new Date(video.createdAt).toLocaleDateString()}</span>
                </div>
              </CardContent>
            </Card>
          ))
        )}
      </div>

      {/* Delete Confirmation Modal */}
      <Modal
        isOpen={deleteConfirmOpen}
        onClose={() => { setDeleteConfirmOpen(false); setSelectedVideo(null); }}
        title="Delete Video"
        description={selectedVideo ? `Are you sure you want to delete "${selectedVideo.title}"? This will also delete all generated clips and cannot be undone.` : ''}
        size="sm"
        footer={
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => { setDeleteConfirmOpen(false); setSelectedVideo(null); }}>Cancel</Button>
            <Button variant="destructive" onClick={handleDelete}>Delete</Button>
          </div>
        }
      />
    </div>
  );
}