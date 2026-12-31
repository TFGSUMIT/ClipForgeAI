//! FFmpeg detection and validation

use std::process::Command;
use std::path::PathBuf;
use anyhow::Result;

#[derive(Debug, Clone, serde::Serialize, serde::Deserialize)]
pub struct FFmpegInfo {
    pub available: bool,
    pub version: Option<String>,
    pub path: String,
    pub encoders: Vec<String>,
    pub hwaccels: Vec<String>,
}

/// Detect FFmpeg installation
pub fn detect_ffmpeg() -> FFmpegInfo {
    // Try to find ffmpeg in PATH or common locations
    let ffmpeg_path = find_ffmpeg();
    
    if let Some(path) = ffmpeg_path {
        let version = get_ffmpeg_version(&path);
        let encoders = get_encoders(&path);
        let hwaccels = get_hwaccels(&path);
        
        FFmpegInfo {
            available: true,
            version,
            path: path.to_string_lossy().to_string(),
            encoders,
            hwaccels,
        }
    } else {
        FFmpegInfo {
            available: false,
            version: None,
            path: String::new(),
            encoders: Vec::new(),
            hwaccels: Vec::new(),
        }
    }
}

/// Find FFmpeg executable
fn find_ffmpeg() -> Option<PathBuf> {
    // Check PATH first
    if let Ok(output) = Command::new("ffmpeg").arg("-version").output() {
        if output.status.success() {
            return Some(PathBuf::from("ffmpeg"));
        }
    }
    
    // Check common Windows locations
    #[cfg(target_os = "windows")]
    {
        let common_paths = [
            r"C:\ffmpeg\bin\ffmpeg.exe",
            r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
            r"C:\Program Files (x86)\ffmpeg\bin\ffmpeg.exe",
            r"C:\Tools\ffmpeg\bin\ffmpeg.exe",
            r"C:\Windows\ffmpeg.exe",
        ];
        
        for path in &common_paths {
            let path_buf = PathBuf::from(path);
            if path_buf.exists() {
                return Some(path_buf);
            }
        }
    }
    
    // Check common Unix locations
    #[cfg(not(target_os = "windows"))]
    {
        let common_paths = [
            "/usr/bin/ffmpeg",
            "/usr/local/bin/ffmpeg",
            "/opt/homebrew/bin/ffmpeg",
            "/opt/ffmpeg/bin/ffmpeg",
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

/// Get FFmpeg version
fn get_ffmpeg_version(ffmpeg_path: &PathBuf) -> Option<String> {
    let output = Command::new(ffmpeg_path)
        .arg("-version")
        .output()
        .ok()?;
    
    if !output.status.success() {
        return None;
    }
    
    let stdout = String::from_utf8_lossy(&output.stdout);
    let first_line = stdout.lines().next()?;
    
    // Parse version from "ffmpeg version X.Y.Z-..."
    let parts: Vec<&str> = first_line.split_whitespace().collect();
    if parts.len() >= 3 {
        Some(parts[2].to_string())
    } else {
        None
    }
}

/// Get available encoders
fn get_encoders(ffmpeg_path: &PathBuf) -> Vec<String> {
    let output = Command::new(ffmpeg_path)
        .args(["-encoders"])
        .output()
        .ok()?;
    
    if !output.status.success() {
        return Vec::new();
    }
    
    let stdout = String::from_utf8_lossy(&output.stdout);
    let mut encoders = Vec::new();
    
    for line in stdout.lines() {
        if line.starts_with(" V") || line.starts_with(" A") {
            let parts: Vec<&str> = line.split_whitespace().collect();
            if parts.len() >= 2 {
                encoders.push(parts[1].to_string());
            }
        }
    }
    
    encoders
}

/// Get hardware acceleration methods
fn get_hwaccels(ffmpeg_path: &PathBuf) -> Vec<String> {
    let output = Command::new(ffmpeg_path)
        .args(["-hwaccels"])
        .output()
        .ok()?;
    
    if !output.status.success() {
        return Vec::new();
    }
    
    let stdout = String::from_utf8_lossy(&output.stdout);
    let mut hwaccels = Vec::new();
    
    for line in stdout.lines().skip(1) { // Skip header
        let trimmed = line.trim();
        if !trimmed.is_empty() {
            hwaccels.push(trimmed.to_string());
        }
    }
    
    hwaccels
}

/// Test FFmpeg with a simple encode
pub fn test_ffmpeg_encode(ffmpeg_path: &PathBuf) -> Result<bool> {
    let output = Command::new(ffmpeg_path)
        .args([
            "-f", "lavfi",
            "-i", "testsrc=duration=1:size=320x240:rate=1",
            "-c:v", "libx264",
            "-t", "1",
            "-f", "null",
            "-"
        ])
        .output()?;
    
    Ok(output.status.success())
}