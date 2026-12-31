import { createContext, useContext, useState, ReactNode } from 'react';
import clsx from 'clsx';

interface TabsContextValue {
  activeTab: string;
  setActiveTab: (tab: string) => void;
}

const TabsContext = createContext<TabsContextValue | null>(null);

export function Tabs({ children, defaultValue, value: controlledValue, onChange }: {
  children: ReactNode;
  defaultValue?: string;
  value?: string;
  onChange?: (value: string) => void;
}) {
  const [uncontrolledValue, setUncontrolledValue] = useState(defaultValue || '');
  const isControlled = controlledValue !== undefined;
  const activeValue = isControlled ? controlledValue : uncontrolledValue;
  const setValue = isControlled ? onChange! : setUncontrolledValue;

  return (
    <TabsContext.Provider value={{ activeTab: activeValue, setActiveTab: setValue }}>
      <div data-tabs>{children}</div>
    </TabsContext.Provider>
  );
}

export function TabsList({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div 
      role="tablist" 
      className={clsx('flex gap-1', className)}
    >
      {children}
    </div>
  );
}

export function TabsTrigger({ 
  value, 
  children, 
  disabled, 
  className 
}: { 
  value: string; 
  children: ReactNode; 
  disabled?: boolean; 
  className?: string;
}) {
  const context = useContext(TabsContext);
  if (!context) {
    throw new Error('TabsTrigger must be used within Tabs');
  }

  const { activeTab, setActiveTab } = context;
  const isActive = activeTab === value;

  return (
    <button
      role="tab"
      aria-selected={isActive}
      aria-disabled={disabled}
      disabled={disabled}
      onClick={() => !disabled && setActiveTab(value)}
      className={clsx(
        'inline-flex items-center justify-center px-4 py-2 text-sm font-medium rounded-lg transition-colors',
        'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent',
        'disabled:opacity-50 disabled:cursor-not-allowed',
        isActive
          ? 'bg-background-tertiary text-accent'
          : 'text-foreground-muted hover:text-foreground hover:bg-background-tertiary',
        className
      )}
    >
      {children}
    </button>
  );
}

export function TabsContent({ 
  value, 
  children, 
  className 
}: { 
  value: string; 
  children: ReactNode; 
  className?: string;
}) {
  const context = useContext(TabsContext);
  if (!context) {
    throw new Error('TabsContent must be used within Tabs');
  }

  const { activeTab } = context;
  const isActive = activeTab === value;

  if (!isActive) return null;

  return (
    <div 
      role="tabpanel" 
      className={clsx('animate-fade-in', className)}
    >
      {children}
    </div>
  );
}