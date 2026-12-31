import { useCallback } from 'react';
import { 
  open as openDialog, 
  save as saveDialog, 
  message as messageDialog,
  confirm as confirmDialog,
} from '@tauri-apps/plugin-dialog';
import { open } from '@tauri-apps/plugin-shell';
import { invoke } from '@tauri-apps/api/core';
import { readTextFile, writeTextFile, BaseDirectory } from '@tauri-apps/plugin-fs';
import { getCurrentWindow } from '@tauri-apps/api/window';

export function useTauriDialog() {
  const openFile = useCallback(async (options?: {
    title?: string;
    filters?: { name: string; extensions: string[] }[];
    multiple?: boolean;
    directory?: boolean;
  }) => {
    try {
      const result = await openDialog({
        title: options?.title,
        filters: options?.filters,
        multiple: options?.multiple,
        directory: options?.directory,
      });
      return result;
    } catch (error) {
      console.error('Failed to open file dialog:', error);
      return null;
    }
  }, []);

  const saveFile = useCallback(async (options?: {
    title?: string;
    filters?: { name: string; extensions: string[] }[];
    defaultPath?: string;
  }) => {
    try {
      const result = await saveDialog({
        title: options?.title,
        filters: options?.filters,
        defaultPath: options?.defaultPath,
      });
      return result;
    } catch (error) {
      console.error('Failed to open save dialog:', error);
      return null;
    }
  }, []);

  const showMessage = useCallback(async (message: string, title?: string, kind?: 'info' | 'warning' | 'error') => {
    try {
      await messageDialog(message, { title, kind });
    } catch (error) {
      console.error('Failed to show message dialog:', error);
    }
  }, []);

  const showConfirm = useCallback(async (message: string, title?: string) => {
    try {
      return await confirmDialog(message, { title });
    } catch (error) {
      console.error('Failed to show confirm dialog:', error);
      return false;
    }
  }, []);

  return {
    openFile,
    saveFile,
    showMessage,
    showConfirm,
  };
}

export function useTauriShell() {
  const openExternal = useCallback(async (url: string) => {
    try {
      await open(url);
    } catch (error) {
      console.error('Failed to open external URL:', error);
    }
  }, []);

  const openPath = useCallback(async (path: string) => {
    try {
      await open(path);
    } catch (error) {
      console.error('Failed to open path:', error);
    }
  }, []);

  return {
    openExternal,
    openPath,
  };
}

export function useTauriWindow() {
  const minimize = useCallback(async () => {
    try {
      const window = getCurrentWindow();
      await window.minimize();
    } catch (error) {
      console.error('Failed to minimize window:', error);
    }
  }, []);

  const maximize = useCallback(async () => {
    try {
      const window = getCurrentWindow();
      await window.maximize();
    } catch (error) {
      console.error('Failed to maximize window:', error);
    }
  }, []);

  const close = useCallback(async () => {
    try {
      const window = getCurrentWindow();
      await window.close();
    } catch (error) {
      console.error('Failed to close window:', error);
    }
  }, []);

  const setTitle = useCallback(async (title: string) => {
    try {
      const window = getCurrentWindow();
      await window.setTitle(title);
    } catch (error) {
      console.error('Failed to set window title:', error);
    }
  }, []);

  return {
    minimize,
    maximize,
    close,
    setTitle,
  };
}

export function useTauriCommands() {
  const processVideo = useCallback(async (url: string, options: Record<string, unknown>) => {
    try {
      return await invoke('process_video', { url, options });
    } catch (error) {
      console.error('Failed to process video:', error);
      throw error;
    }
  }, []);

  const getQueue = useCallback(async () => {
    try {
      return await invoke('get_queue');
    } catch (error) {
      console.error('Failed to get queue:', error);
      throw error;
    }
  }, []);

  const exportClips = useCallback(async (clipIds: number[], preset: string, dest: string) => {
    try {
      return await invoke('export_clips', { clipIds, preset, dest });
    } catch (error) {
      console.error('Failed to export clips:', error);
      throw error;
    }
  }, []);

  const openEditor = useCallback(async (clipId: number) => {
    try {
      return await invoke('open_editor', { clipId });
    } catch (error) {
      console.error('Failed to open editor:', error);
      throw error;
    }
  }, []);

  return {
    processVideo,
    getQueue,
    exportClips,
    openEditor,
  };
}

export function useTauriStore() {
  const get = useCallback(async <T>(key: string): Promise<T | null> => {
    try {
      return await invoke('store_get', { key });
    } catch (error) {
      console.error('Failed to get store value:', error);
      return null;
    }
  }, []);

  const set = useCallback(async (key: string, value: unknown) => {
    try {
      await invoke('store_set', { key, value });
    } catch (error) {
      console.error('Failed to set store value:', error);
    }
  }, []);

  const deleteKey = useCallback(async (key: string) => {
    try {
      await invoke('store_delete', { key });
    } catch (error) {
      console.error('Failed to delete store value:', error);
    }
  }, []);

  return { get, set, delete: deleteKey };
}

export function useTauriFs() {
  const readFile = useCallback(async (path: string, baseDir?: BaseDirectory) => {
    try {
      return await readTextFile(path, { baseDir });
    } catch (error) {
      console.error('Failed to read file:', error);
      return null;
    }
  }, []);

  const writeFile = useCallback(async (path: string, contents: string, baseDir?: BaseDirectory) => {
    try {
      await writeTextFile(path, contents, { baseDir });
      return true;
    } catch (error) {
      console.error('Failed to write file:', error);
      return false;
    }
  }, []);

  return { readFile, writeFile };
}

// Combined hook for easy access
export function useTauri() {
  const dialog = useTauriDialog();
  const shell = useTauriShell();
  const window = useTauriWindow();
  const commands = useTauriCommands();
  const store = useTauriStore();
  const fs = useTauriFs();

  return {
    dialog,
    shell,
    window,
    commands,
    store,
    fs,
  };
}