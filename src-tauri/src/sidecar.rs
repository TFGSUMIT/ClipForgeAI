//! Python sidecar process management

use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::sync::Arc;
use tokio::sync::Mutex;
use tauri::{AppHandle, Manager, Runtime};
use anyhow::{Context, Result};

static PYTHON_SIDECAR: Mutex<Option<tokio::process::Child>> = Mutex::const_new(None);

/// Spawn the Python FastAPI sidecar process
pub async fn spawn_python_sidecar<R: Runtime>(app: &AppHandle<R>) -> Result<()> {
    let python_path = find_python_executable().await?;
    let sidecar_path = get_sidecar_path(&app)?;
    
    println!("Starting Python sidecar from: {:?}", sidecar_path);
    println!("Using Python: {:?}", python_path);
    
    // Check if main.py exists
    let main_py = sidecar_path.join("main.py");
    if !main_py.exists() {
        return Err(anyhow::anyhow!("Python sidecar not found at {:?}", main_py));
    }
    
    // Spawn the process
    let mut child = Command::new(&python_path)
        .arg("main.py")
        .current_dir(&sidecar_path)
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .context("Failed to spawn Python sidecar")?;
    
    // Store the process handle
    let mut guard = PYTHON_SIDECAR.lock().await;
    *guard = Some(child);
    
    println!("Python sidecar started successfully");
    Ok(())
}

/// Find Python executable
async fn find_python_executable() -> Result<PathBuf> {
    // Try common Python commands
    let candidates = [
        "python3",
        "python",
        "py",
    ];
    
    for candidate in &candidates {
        if let Ok(output) = Command::new(candidate).arg("--version").output() {
            if output.status.success() {
                let version = String::from_utf8_lossy(&output.stdout);
                println!("Found Python: {} ({})", candidate, version.trim());
                return Ok(PathBuf::from(candidate));
            }
        }
    }
    
    // On Windows, try to find Python in common locations
    #[cfg(target_os = "windows")]
    {
        let common_paths = [
            r"C:\Python312\python.exe",
            r"C:\Python311\python.exe",
            r"C:\Python310\python.exe",
            r"C:\Program Files\Python312\python.exe",
            r"C:\Program Files\Python311\python.exe",
            r"C:\Program Files\Python310\python.exe",
        ];
        
        for path in &common_paths {
            if Path::new(path).exists() {
                return Ok(PathBuf::from(path));
            }
        }
    }
    
    Err(anyhow::anyhow!("Python not found. Please install Python 3.11+ and ensure it's in PATH"))
}

/// Get the path to the Python sidecar directory
fn get_sidecar_path<R: Runtime>(app: &AppHandle<R>) -> Result<PathBuf> {
    // In development, use the local python directory
    #[cfg(debug_assertions)]
    {
        let dev_path = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .join("..")
            .join("..")
            .join("python");
        if dev_path.exists() {
            return Ok(dev_path.canonicalize()?);
        }
    }
    
    // In production, use the sidecar directory
    let resource_dir = app.path().resource_dir()?;
    let sidecar_path = resource_dir.join("python");
    
    if sidecar_path.exists() {
        return Ok(sidecar_path);
    }
    
    Err(anyhow::anyhow!("Python sidecar directory not found"))
}

/// Stop the Python sidecar process
pub async fn stop_python_sidecar() -> Result<()> {
    let mut guard = PYTHON_SIDECAR.lock().await;
    if let Some(mut child) = guard.take() {
        child.kill().await?;
        println!("Python sidecar stopped");
    }
    Ok(())
}

/// Check if Python sidecar is running
pub async fn is_python_sidecar_running() -> bool {
    let guard = PYTHON_SIDECAR.lock().await;
    guard.is_some()
}