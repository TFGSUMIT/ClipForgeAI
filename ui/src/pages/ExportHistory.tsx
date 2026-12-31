import React, { useState, useEffect } from 'react';
import { Download, FileVideo, Trash2, MoreVertical, ExternalLink, Clock, CheckCircle, Loader2, XCircle, RefreshCw, ChevronRight } from 'lucide-react';
import { Card, CardHeader, CardTitle, CardContent, Button, Badge, Progress, Dropdown, Modal, Select, Skeleton, SkeletonTable } from '@components/ui';
import { useApi } from '@hooks/useApi';
import { useStore } from '@store/useStore';
import clsx from 'clsx';

interface ExportRecord {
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

export function ExportHistory() {
  const { getExports, deleteExport, retryExport, openExportFolder } = useApi();
  const { addNotification } = useStore();
  
  const [exports, setExports] = useState<ExportRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [filterStatus, setFilterStatus] = useState<'all' | 'completed' | 'failed' | 'exporting'>('all');
  const [selectedExport, setSelectedExport] = useState<ExportRecord | null>(null);
  const [deleteConfirmOpen, setDeleteConfirmOpen] = useState(false);

  const fetchExports = async () => {
    try {
      const data = await getExports();
      setExports(data);
    } catch (error) {
      console.error('Failed to fetch exports:', error);
      addNotification({ type: 'error', message: 'Failed to load export history' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchExports();
    const interval = setInterval(fetchExports, 5000);
    return () => clearInterval(interval);
  }, []);

  const handleDelete = async () => {
    if (!selectedExport) return;
    try {
      await deleteExport(selectedExport.id);
      addNotification({ type: 'success', message: 'Export record deleted' });
      fetchExports();
    } catch (error) {
      addNotification({ type: 'error', message: 'Failed to delete export record' });
    } finally {
      setDeleteConfirmOpen(false);
      setSelectedExport(null);
    }
  };

  const handleRetry = async (exportId: string) => {
    try {
      await retryExport(exportId);
      addNotification({ type: 'success', message: 'Export restarted' });
      fetchExports();
    } catch (error) {
      addNotification({ type: 'error', message: 'Failed to restart export' });
    }
  };

  const handleOpenFolder = async (filePath: string) => {
    try {
      await openExportFolder(filePath);
    } catch (error) {
      addNotification({ type: 'error', message: 'Failed to open folder' });
    }
  };

  const filteredExports = exports.filter(e => 
    filterStatus === 'all' || e.status === filterStatus
  );

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const formatDuration = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  const getStatusBadge = (status: ExportRecord['status']) => {
    switch (status) {
      case 'completed': return <Badge variant="success">Completed</Badge>;
      case 'exporting': return <Badge variant="warning">Exporting</Badge>;
      case 'failed': return <Badge variant="destructive">Failed</Badge>;
    }
  };

  if (loading) {
    return (
      <div className="page-content animate-fade-in">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="page-title">Export History</h1>
            <p className="page-subtitle">Track your exported clips</p>
          </div>
        </div>
        <Card>
          <CardContent><SkeletonTable rows={5} /></CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="page-content animate-fade-in">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="page-title">Export History</h1>
          <p className="page-subtitle">Track your exported clips</p>
        </div>
      </div>

      {/* Filter */}
      <Card className="mb-6">
        <CardContent className="py-4">
          <div className="flex flex-col sm:flex-row gap-4">
            <Select
              value={filterStatus}
              onChange={setFilterStatus}
              options={[
                { value: 'all', label: 'All' },
                { value: 'completed', label: 'Completed' },
                { value: 'exporting', label: 'Exporting' },
                { value: 'failed', label: 'Failed' },
              ]}
              className="w-full sm:w-48"
            />
            <div className="text-sm text-foreground-muted">
              {exports.length} total exports • {exports.filter(e => e.status === 'completed').length} completed
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Export Table */}
      <Card>
        <CardContent className="p-0">
          {filteredExports.length === 0 ? (
            <div className="empty-state py-12">
              <Download className="empty-state-icon w-12 h-12" />
              <p className="empty-state-title">No exports found</p>
              <p className="empty-state-description">
                {exports.length === 0 ? 'Export clips from the Clip Review page' : 'Try adjusting your filter'}
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="table">
                <thead>
                  <tr>
                    <th className="w-8"></th>
                    <th>Clip</th>
                    <th>Video</th>
                    <th>Preset</th>
                    <th>Size</th>
                    <th>Duration</th>
                    <th>Status</th>
                    <th>Date</th>
                    <th className="w-48">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredExports.map((exportItem) => (
                    <tr key={exportItem.id}>
                      <td>
                        <FileVideo className="w-5 h-5 text-foreground-muted" />
                      </td>
                      <td>
                        <div>
                          <p className="font-medium text-foreground truncate max-w-xs">{exportItem.clipTitle}</p>
                        </div>
                      </td>
                      <td>
                        <p className="text-foreground-muted truncate max-w-xs">{exportItem.videoTitle}</p>
                      </td>
                      <td>
                        <Badge variant="neutral" className="text-xs">{exportItem.preset}</Badge>
                      </td>
                      <td className="font-mono text-sm">{formatFileSize(exportItem.fileSize)}</td>
                      <td className="font-mono text-sm">{formatDuration(exportItem.duration)}</td>
                      <td>{getStatusBadge(exportItem.status)}</td>
                      <td className="text-sm text-foreground-muted">{new Date(exportItem.createdAt).toLocaleString()}</td>
                      <td>
                        <div className="flex items-center gap-2">
                          {exportItem.status === 'completed' && (
                            <>
                              <Button variant="ghost" size="sm" onClick={() => handleOpenFolder(exportItem.filePath)}>
                                <ExternalLink className="w-4 h-4" />
                              </Button>
                            </>
                          )}
                          {exportItem.status === 'exporting' && (
                            <div className="w-24">
                              <Progress value={exportItem.progress} size="sm" showLabel />
                            </div>
                          )}
                          {exportItem.status === 'failed' && (
                            <>
                              <Button variant="ghost" size="sm" onClick={() => handleRetry(exportItem.id)}>
                                <RefreshCw className="w-4 h-4" />
                              </Button>
                            </>
                          )}
                          <Dropdown
                            trigger={<button className="p-1 rounded-lg text-foreground-muted hover:text-foreground hover:bg-background-secondary transition-colors"><MoreVertical className="w-4 h-4" /></button>}
                            items={[
                              ...(exportItem.status === 'completed' ? [
                                { label: 'Open Folder', icon: <ExternalLink className="w-4 h-4" />, onClick: () => handleOpenFolder(exportItem.filePath) },
                              ] : []),
                              { label: 'Retry', icon: <RefreshCw className="w-4 h-4" />, onClick: () => handleRetry(exportItem.id), disabled: exportItem.status === 'exporting' },
                              { divider: true },
                              { label: 'Delete Record', icon: <Trash2 className="w-4 h-4" />, onClick: () => { setSelectedExport(exportItem); setDeleteConfirmOpen(true); }, destructive: true },
                            ]}
                          />
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Delete Confirmation Modal */}
      <Modal
        isOpen={deleteConfirmOpen}
        onClose={() => { setDeleteConfirmOpen(false); setSelectedExport(null); }}
        title="Delete Export Record"
        description={selectedExport ? `Remove "${selectedExport.clipTitle}" from export history? The actual file will not be deleted.` : ''}
        size="sm"
        footer={
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => { setDeleteConfirmOpen(false); setSelectedExport(null); }}>Cancel</Button>
            <Button variant="destructive" onClick={handleDelete}>Delete</Button>
          </div>
        }
      />
    </div>
  );
}