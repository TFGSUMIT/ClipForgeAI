import { NavLink, useLocation } from 'react-router-dom';
import { 
  LayoutDashboard, 
  FolderKanban, 
  Video, 
  Sparkles, 
  ClipboardCheck, 
  Download, 
  Settings,
  ChevronLeft,
  ChevronRight
} from 'lucide-react';
import { useStore } from '@store/useStore';
import clsx from 'clsx';

const navigation = [
  { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
  { name: 'Projects', href: '/projects', icon: FolderKanban },
  { name: 'Video Library', href: '/library', icon: Video },
  { name: 'AI Clip Generator', href: '/generate', icon: Sparkles },
  { name: 'Clip Review', href: '/review', icon: ClipboardCheck },
  { name: 'Export History', href: '/exports', icon: Download },
  { name: 'Settings', href: '/settings', icon: Settings },
] as const;

export function Sidebar() {
  const location = useLocation();
  const { isSidebarOpen, toggleSidebar } = useStore();

  return (
    <aside
      className={clsx(
        'sidebar transition-all duration-200 z-40',
        isSidebarOpen ? 'w-64' : 'w-16'
      )}
    >
      {/* Logo / Brand */}
      <div className="flex items-center justify-between h-16 px-4 border-b border-border">
        <div className={clsx('flex items-center gap-3 transition-opacity duration-150', !isSidebarOpen && 'opacity-0 w-0')}>
          <div className="w-8 h-8 rounded-lg bg-accent flex items-center justify-center">
            <Sparkles className="w-5 h-5 text-background" />
          </div>
          <span className="font-semibold text-foreground whitespace-nowrap">ClipForge</span>
        </div>
        <button
          onClick={toggleSidebar}
          className="p-1.5 rounded-lg text-foreground-muted hover:text-foreground hover:bg-background-tertiary transition-colors"
          aria-label={isSidebarOpen ? 'Collapse sidebar' : 'Expand sidebar'}
        >
          {isSidebarOpen ? <ChevronLeft className="w-5 h-5" /> : <ChevronRight className="w-5 h-5" />}
        </button>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-2 py-4 space-y-1 overflow-y-auto">
        {navigation.map((item) => {
          const isActive = location.pathname === item.href;
          return (
            <NavLink
              key={item.name}
              to={item.href}
              className={({ isActive }) => clsx(
                'sidebar-item rounded-xl group',
                isActive && 'sidebar-item-active'
              )}
              title={isSidebarOpen ? undefined : item.name}
            >
              <item.icon className="w-5 h-5 flex-shrink-0" aria-hidden="true" />
              <span className={clsx('transition-opacity duration-150', !isSidebarOpen && 'opacity-0 w-0')}>
                {item.name}
              </span>
            </NavLink>
          );
        })}
      </nav>

      {/* Footer - Version info */}
      <div className="p-4 border-t border-border">
        <div className={clsx('text-xs text-foreground-subtle transition-opacity duration-150', !isSidebarOpen && 'opacity-0')}>
          <p>ClipForge AI v0.1.0</p>
          <p className="mt-1">Early Development</p>
        </div>
      </div>
    </aside>
  );
}