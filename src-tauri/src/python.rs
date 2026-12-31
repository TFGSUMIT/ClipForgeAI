//! Python environment detection and validation

use std::process::Command;
use std::path::PathBuf;
use anyhow::Result;
use serde::{Serialize, Deserialize};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PythonInfo {
    pub available: bool,
    pub version: Option<String>,
    pub path: String,
    pub packages: Vec<PythonPackage>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PythonPackage {
    pub name: String,
    pub version: String,
}

/// Detect Python installation
pub fn detect_python() -> PythonInfo {
    let python_path = find_python();
    
    if let Some(path) = python_path {
        let version = get_python_version(&path);
        let packages = get_installed_packages(&path);
        
        PythonInfo {
            available: true,
            version,
            path: path.to_string_lossy().to_string(),
            packages,
        }
    } else {
        PythonInfo {
            available: false,
            version: None,
            path: String::new(),
            packages: Vec::new(),
        }
    }
}

/// Find Python executable
fn find_python() -> Option<PathBuf> {
    let candidates = ["python3", "python", "py"];
    
    for candidate in &candidates {
        if let Ok(output) = Command::new(candidate).arg("--version").output() {
            if output.status.success() {
                return Some(PathBuf::from(candidate));
            }
        }
    }
    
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
            let path_buf = PathBuf::from(path);
            if path_buf.exists() {
                return Some(path_buf);
            }
        }
    }
    
    None
}

/// Get Python version
fn get_python_version(python_path: &PathBuf) -> Option<String> {
    let output = Command::new(python_path)
        .arg("--version")
        .output()
        .ok()?;
    
    if !output.status.success() {
        return None;
    }
    
    let stdout = String::from_utf8_lossy(&output.stdout);
    let version = stdout.trim().strip_prefix("Python ")?;
    Some(version.to_string())
}

/// Get installed packages
fn get_installed_packages(python_path: &PathBuf) -> Vec<PythonPackage> {
    let output = Command::new(python_path)
        .args(["-m", "pip", "list", "--format=json"])
        .output()
        .ok()?;
    
    if !output.status.success() {
        return Vec::new();
    }
    
    let stdout = String::from_utf8_lossy(&output.stdout);
    
    #[derive(serde::Deserialize)]
    struct PipPackage {
        name: String,
        version: String,
    }
    
    match serde_json::from_str::<Vec<PipPackage>>(&stdout) {
        Ok(packages) => packages
            .into_iter()
            .map(|p| PythonPackage {
                name: p.name,
                version: p.version,
            })
            .collect(),
        Err(_) => Vec::new(),
    }
}

/// Check if required packages are installed
pub fn check_required_packages(python_path: &PathBuf) -> Vec<String> {
    let required = [
        "fastapi",
        "uvicorn",
        "pydantic",
        "pydantic-settings",
        "sqlalchemy",
        "alembic",
        "aiosqlite",
        "python-multipart",
        "python-dotenv",
        "tomli",
        "tomli-w",
        "httpx",
        "websockets",
        "loguru",
        "ffmpeg-python",
    ];
    
    let installed = get_installed_packages(python_path);
    let installed_names: std::collections::HashSet<_> = 
        installed.iter().map(|p| p.name.to_lowercase()).collect();
    
    required
        .iter()
        .filter(|pkg| !installed_names.contains(&pkg.to_lowercase()))
        .map(|s| s.to_string())
        .collect()
}