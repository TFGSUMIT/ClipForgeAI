//! Tauri IPC commands for frontend-backend communication

use serde::{Deserialize, Serialize};
use tauri::{AppHandle, Manager, Runtime, Window, WebviewWindowBuilder};
use std::process::Command;
use anyhow::Result;

#[derive(Debug, Serialize, Deserialize)]
pub struct ProcessOptions {
    pub url: Option<String>,
    pub file: Option<String>,
    pub source_type: String,
    pub title: Option<String>,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct JobResponse {
    pub id: i64,
    pub message: String,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct QueueResponse {
    pub jobs: Vec<serde_json::Value>,
    pub paused: bool,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct ExportOptions {
    pub clip_ids: Vec<i64>,
    pub preset: String,
    pub destination: String,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct SettingsResponse {
    pub app: serde_json::Value,
    pub video: serde_json::Value,
    pub tracking: serde_json::Value,
    pub transcription: serde_json::Value,
    pub ai: serde_json::Value,
    pub scoring: serde_json::Value,
    pub clips: serde_json::Value,
    pub queue: serde_json::Value,
    pub publish: serde_json::Value,
    pub editor: serde_json::Value,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct FFmpegTestResult {
    pub success: bool,
    pub version: Option<String>,
    pub error: Option<String>,
    pub path: String,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct APIKeyTestResult {
    pub success: bool,
    pub error: Option<String>,
}

/// Process a video (download, transcribe, generate clips)
#[tauri::command]
pub async fn process_video<R: Runtime>(
    window: Window<R>,
    url: String,
    options: ProcessOptions,
) -> Result<JobResponse, String> {
    // Call the Python FastAPI backend
    let client = reqwest::Client::new();
    let response = client
        .post("http://127.0.0.1:8765/api/jobs")
        .json(&serde_json::json!({
            "type": "process_video",
            "payload": {
                "url": url,
                "source_type": options.source_type,
            }
        }))
        .send()
        .await
        .map_err(|e| e.to_string())?;
    
    let job: JobResponse = response
        .json()
        .await
        .map_err(|e| e.to_string())?;
    
    Ok(job)
}

/// Get the current job queue state
#[tauri::command]
pub async fn get_queue<R: Runtime>(window: Window<R>) -> Result<QueueResponse, String> {
    let client = reqwest::Client::new();
    let response = client
        .get("http://127.0.0.1:8765/api/jobs")
        .send()
        .await
        .map_err(|e| e.to_string())?;
    
    let jobs: Vec<serde_json::Value> = response
        .json()
        .await
        .map_err(|e| e.to_string())?;
    
    Ok(QueueResponse { jobs, paused: false })
}

/// Export clips to a destination folder
#[tauri::command]
pub async fn export_clips<R: Runtime>(
    window: Window<R>,
    clip_ids: Vec<i64>,
    preset: String,
    dest: String,
) -> Result<JobResponse, String> {
    let client = reqwest::Client::new();
    let response = client
        .post("http://127.0.0.1:8765/api/exports/batch")
        .json(&serde_json::json!({
            "clip_ids": clip_ids,
            "preset": preset,
            "output_dir": dest,
        }))
        .send()
        .await
        .map_err(|e| e.to_string())?;
    
    let result: serde_json::Value = response
        .json()
        .await
        .map_err(|e| e.to_string())?;
    
    Ok(JobResponse {
        id: 0,
        message: result["message"].as_str().unwrap_or("Export started").to_string(),
    })
}

/// Open the editor for a specific clip
#[tauri::command]
pub async fn open_editor<R: Runtime>(
    window: Window<R>,
    clip_id: i64,
) -> Result<(), String> {
    // Navigate to the editor page with the clip_id
    window.eval(&format!("window.location.href = '/review?clip={}'", clip_id))
        .map_err(|e| e.to_string())?;
    
    Ok(())
}

/// Get current settings from Python backend
#[tauri::command]
pub async fn get_settings<R: Runtime>(window: Window<R>) -> Result<SettingsResponse, String> {
    let client = reqwest::Client::new();
    let response = client
        .get("http://127.0.0.1:8765/api/settings")
        .send()
        .await
        .map_err(|e| e.to_string())?;
    
    let settings: SettingsResponse = response
        .json()
        .await
        .map_err(|e| e.to_string())?;
    
    Ok(settings)
}

/// Update settings in Python backend
#[tauri::command]
pub async fn update_settings<R: Runtime>(
    window: Window<R>,
    settings: serde_json::Value,
) -> Result<SettingsResponse, String> {
    let client = reqwest::Client::new();
    let response = client
        .patch("http://127.0.0.1:8765/api/settings")
        .json(&settings)
        .send()
        .await
        .map_err(|e| e.to_string())?;
    
    let settings: SettingsResponse = response
        .json()
        .await
        .map_err(|e| e.to_string())?;
    
    Ok(settings)
}

/// Test FFmpeg installation
#[tauri::command]
pub async fn test_ffmpeg<R: Runtime>(window: Window<R>) -> Result<FFmpegTestResult, String> {
    let client = reqwest::Client::new();
    let response = client
        .post("http://127.0.0.1:8765/api/settings/test-ffmpeg")
        .send()
        .await
        .map_err(|e| e.to_string())?;
    
    let result: FFmpegTestResult = response
        .json()
        .await
        .map_err(|e| e.to_string())?;
    
    Ok(result)
}

/// Test an API key
#[tauri::command]
pub async fn test_api_key<R: Runtime>(
    window: Window<R>,
    provider: String,
) -> Result<APIKeyTestResult, String> {
    let client = reqwest::Client::new();
    let response = client
        .post("http://127.0.0.1:8765/api/settings/test-api-key")
        .json(&serde_json::json!({ "provider": provider }))
        .send()
        .await
        .map_err(|e| e.to_string())?;
    
    let result: APIKeyTestResult = response
        .json()
        .await
        .map_err(|e| e.to_string())?;
    
    Ok(result)
}

/// Minimize the window
#[tauri::command]
pub async fn minimize_window<R: Runtime>(window: Window<R>) -> Result<(), String> {
    window.minimize().map_err(|e| e.to_string())
}

/// Maximize the window
#[tauri::command]
pub async fn maximize_window<R: Runtime>(window: Window<R>) -> Result<(), String> {
    window.maximize().map_err(|e| e.to_string())
}

/// Close the window
#[tauri::command]
pub async fn close_window<R: Runtime>(window: Window<R>) -> Result<(), String> {
    window.close().map_err(|e| e.to_string())
}