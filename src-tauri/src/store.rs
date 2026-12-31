//! Persistent key-value store for settings and window state

use tauri::{AppHandle, Manager, Runtime};
use tauri_plugin_store::StoreExt;
use serde::{Deserialize, Serialize};
use std::collections::HashMap;
use anyhow::Result;

const STORE_PATH: &str = "store.bin";

#[derive(Debug, Serialize, Deserialize, Default)]
pub struct AppStore {
    pub window_state: Option<WindowState>,
    pub settings: HashMap<String, serde_json::Value>,
    pub recent_paths: Vec<String>,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct WindowState {
    pub x: f64,
    pub y: f64,
    pub width: f64,
    pub height: f64,
    pub maximized: bool,
}

/// Initialize the store
pub fn init_store<R: Runtime>(app: &AppHandle<R>) -> Result<()> {
    let _store = app.store(STORE_PATH)?;
    Ok(())
}

/// Get a value from the store
pub async fn get_store_value<R: Runtime, T: for<'de> serde::Deserialize<'de>>(
    app: &AppHandle<R>,
    key: &str,
) -> Result<Option<T>> {
    let store = app.store(STORE_PATH)?;
    let value = store.get(key).cloned();
    if let Some(v) = value {
        Ok(Some(serde_json::from_value(v)?))
    } else {
        Ok(None)
    }
}

/// Set a value in the store
pub async fn set_store_value<R: Runtime, T: serde::Serialize>(
    app: &AppHandle<R>,
    key: &str,
    value: &T,
) -> Result<()> {
    let store = app.store(STORE_PATH)?;
    store.set(key, serde_json::to_value(value)?)?;
    store.save()?;
    Ok(())
}

/// Delete a value from the store
pub async fn delete_store_value<R: Runtime>(
    app: &AppHandle<R>,
    key: &str,
) -> Result<()> {
    let store = app.store(STORE_PATH)?;
    store.delete(key)?;
    store.save()?;
    Ok(())
}

/// Save window state
pub async fn save_window_state<R: Runtime>(
    app: &AppHandle<R>,
    window: &tauri::WebviewWindow<R>,
) -> Result<()> {
    let state = WindowState {
        x: window.outer_position()?.x as f64,
        y: window.outer_position()?.y as f64,
        width: window.outer_size()?.width as f64,
        height: window.outer_size()?.height as f64,
        maximized: window.is_maximized()?,
    };
    
    set_store_value(app, "window_state", &state).await
}

/// Load window state
pub async fn load_window_state<R: Runtime>(
    app: &AppHandle<R>,
) -> Result<Option<WindowState>> {
    get_store_value(app, "window_state").await
}

/// Add a recent path
pub async fn add_recent_path<R: Runtime>(
    app: &AppHandle<R>,
    path: String,
) -> Result<()> {
    let mut paths: Vec<String> = get_store_value(app, "recent_paths").await?.unwrap_or_default();
    
    // Remove if already exists
    paths.retain(|p| p != &path);
    
    // Add to front
    paths.insert(0, path);
    
    // Keep only last 20
    paths.truncate(20);
    
    set_store_value(app, "recent_paths", &paths).await
}

/// Get recent paths
pub async fn get_recent_paths<R: Runtime>(
    app: &AppHandle<R>,
) -> Result<Vec<String>> {
    get_store_value(app, "recent_paths").await?.map(|v| v).ok_or_else(|| anyhow::anyhow!("No recent paths"))
}