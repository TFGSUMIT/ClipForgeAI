import React, { useState, useEffect } from 'react';
import { FolderKanban, Plus, Search, Filter, MoreVertical, Clock, CheckCircle, XCircle, Loader2, ArrowUpDown } from 'lucide-react';
import { Card, CardHeader, CardTitle, CardContent, Button, Badge, Progress, Dropdown, Select, Skeleton, SkeletonTable, Modal, Input } from '@components/ui';
import { useApi } from '@hooks/useApi';
import { useStore } from '@store/useStore';
import clsx from 'clsx';

interface Project {
  id: string;
  name: string;
  videoCount: number;
  clipCount: number;
  status: 'active' | 'completed' | 'archived';
  createdAt: string;
  updatedAt: string;
}

export function Projects() {
  const { getProjects, createProject, deleteProject } = useApi();
  const { addNotification } = useStore();
  
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [newProjectName, setNewProjectName] = useState('');
  const [creating, setCreating] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<'all' | 'active' | 'completed' | 'archived'>('all');

  const fetchProjects = async () => {
    try {
      const data = await getProjects();
      setProjects(data);
    } catch (error) {
      console.error('Failed to fetch projects:', error);
      addNotification({ type: 'error', message: 'Failed to load projects' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchProjects();
  }, []);

  const handleCreateProject = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newProjectName.trim()) return;
    
    setCreating(true);
    try {
      await createProject({ name: newProjectName.trim() });
      setNewProjectName('');
      setCreateModalOpen(false);
      addNotification({ type: 'success', message: 'Project created' });
      fetchProjects();
    } catch (error) {
      addNotification({ type: 'error', message: 'Failed to create project' });
    } finally {
      setCreating(false);
    }
  };

  const handleDeleteProject = async (projectId: string) => {
    if (!confirm('Are you sure you want to delete this project? This action cannot be undone.')) return;
    
    try {
      await deleteProject(projectId);
      addNotification({ type: 'success', message: 'Project deleted' });
      fetchProjects();
    } catch (error) {
      addNotification({ type: 'error', message: 'Failed to delete project' });
    }
  };

  const filteredProjects = projects.filter(p => {
    const matchesSearch = p.name.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesStatus = statusFilter === 'all' || p.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  const getStatusBadge = (status: Project['status']) => {
    switch (status) {
      case 'active': return <Badge variant="info">Active</Badge>;
      case 'completed': return <Badge variant="success">Completed</Badge>;
      case 'archived': return <Badge variant="neutral">Archived</Badge>;
    }
  };

  if (loading) {
    return (
      <div className="page-content animate-fade-in">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="page-title">Projects</h1>
            <p className="page-subtitle">Manage your video projects</p>
          </div>
          <Button><Plus className="w-4 h-4" /> New Project</Button>
        </div>
        <Card>
          <CardContent><SkeletonTable rows={5} /></CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="page-content animate-fade-in">
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="page-title">Projects</h1>
          <p className="page-subtitle">Manage your video projects</p>
        </div>
        <Button onClick={() => setCreateModalOpen(true)}>
          <Plus className="w-4 h-4" /> New Project
        </Button>
      </div>

      {/* Search and Filter */}
      <Card className="mb-6">
        <CardContent className="py-4">
          <div className="flex flex-col sm:flex-row gap-4">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-foreground-subtle" />
              <input
                type="text"
                placeholder="Search projects..."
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
                { value: 'active', label: 'Active' },
                { value: 'completed', label: 'Completed' },
                { value: 'archived', label: 'Archived' },
              ]}
              className="w-full sm:w-48"
            />
          </div>
        </CardContent>
      </Card>

      {/* Projects Grid */}
      <div className="grid-auto-fit">
        {filteredProjects.length === 0 ? (
          <div className="col-span-full empty-state">
            <FolderKanban className="empty-state-icon w-12 h-12" />
            <p className="empty-state-title">No projects found</p>
            <p className="empty-state-description">{projects.length === 0 ? 'Create your first project to get started' : 'Try adjusting your search or filter'}</p>
            {projects.length === 0 && (
              <Button onClick={() => setCreateModalOpen(true)} className="mt-4">
                <Plus className="w-4 h-4" /> Create Project
              </Button>
            )}
          </div>
        ) : (
          filteredProjects.map((project) => (
            <Card key={project.id} variant="hover">
              <CardContent className="p-4">
                <div className="flex items-start justify-between">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <h3 className="font-semibold text-foreground truncate">{project.name}</h3>
                      {getStatusBadge(project.status)}
                    </div>
                    <div className="flex flex-wrap items-center gap-4 text-sm text-foreground-muted mt-2">
                      <span className="flex items-center gap-1"><FolderKanban className="w-4 h-4" /> {project.videoCount} videos</span>
                      <span className="flex items-center gap-1"><CheckCircle className="w-4 h-4" /> {project.clipCount} clips</span>
                      <span>Updated {new Date(project.updatedAt).toLocaleDateString()}</span>
                    </div>
                  </div>
                  <Dropdown
                    trigger={<button className="p-1.5 rounded-lg text-foreground-muted hover:text-foreground hover:bg-background-secondary transition-colors"><MoreVertical className="w-5 h-5" /></button>}
                    items={[
                      { label: 'Open Project', icon: <ArrowUpDown className="w-4 h-4" />, onClick: () => {} },
                      { label: 'Duplicate', icon: <Plus className="w-4 h-4" />, onClick: () => {} },
                      { divider: true },
                      { label: 'Archive', icon: <FolderKanban className="w-4 h-4" />, onClick: () => {} },
                      { label: 'Delete', icon: <XCircle className="w-4 h-4" />, onClick: () => handleDeleteProject(project.id), destructive: true },
                    ]}
                  />
                </div>
              </CardContent>
            </Card>
          ))
        )}
      </div>

      {/* Create Project Modal */}
      <Modal
        isOpen={createModalOpen}
        onClose={() => { setCreateModalOpen(false); setNewProjectName(''); }}
        title="Create New Project"
        description="Give your project a name to organize related videos"
        size="sm"
      >
        <form onSubmit={handleCreateProject} className="space-y-4">
          <Input
            label="Project Name"
            placeholder="My Podcast Clips"
            value={newProjectName}
            onChange={(e) => setNewProjectName(e.target.value)}
            required
            autoFocus
          />
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => { setCreateModalOpen(false); setNewProjectName(''); }}>Cancel</Button>
            <Button type="submit" loading={creating}>Create Project</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}