import { Routes, Route, Navigate } from 'react-router-dom';
import { Sidebar } from '@components/layout/Sidebar';
import { Dashboard } from '@pages/Dashboard';
import { Projects } from '@pages/Projects';
import { VideoLibrary } from '@pages/VideoLibrary';
import { AIClipGenerator } from '@pages/AIClipGenerator';
import { ClipReview } from '@pages/ClipReview';
import { ExportHistory } from '@pages/ExportHistory';
import { Settings } from '@pages/Settings';
import { useStore } from '@store/useStore';

function Layout() {
  const { isSidebarOpen, toggleSidebar } = useStore();
  
  return (
    <div className="flex h-screen bg-background-default overflow-hidden">
      <Sidebar />
      <main className="flex-1 flex flex-col overflow-hidden">
        <div className="flex-1 overflow-y-auto">
          <Routes>
            <Route path="/" element={<Navigate to="/dashboard" replace />} />
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/projects" element={<Projects />} />
            <Route path="/library" element={<VideoLibrary />} />
            <Route path="/generate" element={<AIClipGenerator />} />
            <Route path="/review" element={<ClipReview />} />
            <Route path="/exports" element={<ExportHistory />} />
            <Route path="/settings" element={<Settings />} />
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </div>
      </main>
    </div>
  );
}

export default function App() {
  return <Layout />;
}