#!/usr/bin/env python
"""Test script to run the full transcription pipeline with a real YouTube video."""

import httpx
import time
import json

BASE_URL = "http://127.0.0.1:8765/api"

def create_job(url: str):
    """Create a process video job."""
    r = httpx.post(f"{BASE_URL}/jobs", json={
        "type": "process",
        "payload": {"url": url, "source_type": "url"}
    }, timeout=30)
    r.raise_for_status()
    return r.json()

def poll_job(job_id: int, max_wait: int = 600):
    """Poll job until completion."""
    print(f"Polling job {job_id}...")
    for i in range(max_wait // 10):
        time.sleep(10)
        r = httpx.get(f"{BASE_URL}/jobs/{job_id}", timeout=10)
        r.raise_for_status()
        job = r.json()
        print(f"  Progress: {job['progress']}% - Stage: {job.get('current_stage', 'unknown')} - Status: {job['status']}")
        if job['status'] in ['completed', 'failed']:
            if job['status'] == 'failed':
                print(f"  ERROR: {job.get('error_msg', 'Unknown error')}")
            return job
    raise TimeoutError(f"Job {job_id} timed out after {max_wait}s")

def get_video(video_id: str):
    """Get video details."""
    r = httpx.get(f"{BASE_URL}/videos/{video_id}", timeout=10)
    r.raise_for_status()
    return r.json()

def get_transcript(video_id: str):
    """Get video transcript."""
    r = httpx.get(f"{BASE_URL}/videos/{video_id}/transcript", timeout=10)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    return r.json()

def get_clips(video_id: str):
    """Get clips for video."""
    r = httpx.get(f"{BASE_URL}/videos/{video_id}/clips", timeout=10)
    r.raise_for_status()
    return r.json()

def main():
    # Test with a short YouTube video (Rick Astley - Never Gonna Give You Up)
    test_url = "https://www.youtube.com/watch?v=9bZkp7q19f0"
    
    print("=" * 60)
    print("ClipForge AI - Transcription Pipeline Test")
    print("=" * 60)
    print(f"Test URL: {test_url}")
    print()
    
    # Step 1: Create job
    print("Step 1: Creating job...")
    job = create_job(test_url)
    job_id = job['id']
    video_id = job.get('video_id')
    print(f"  Job ID: {job_id}")
    print(f"  Video ID: {video_id}")
    print()
    
    # Step 2: Poll job
    print("Step 2: Waiting for processing to complete...")
    try:
        job = poll_job(job_id, max_wait=600)
    except Exception as e:
        print(f"  ERROR: {e}")
        return
    print()
    
    # Step 3: Check video
    if video_id:
        print("Step 3: Checking video details...")
        video = get_video(video_id)
        print(f"  Title: {video.get('title')}")
        print(f"  Status: {video.get('status')}")
        print(f"  Duration: {video.get('duration_sec')}s")
        print(f"  File size: {video.get('file_size')} bytes")
        print()
        
        # Step 4: Check transcript
        print("Step 4: Checking transcript...")
        transcript = get_transcript(video_id)
        if transcript:
            print(f"  Language: {transcript.get('language')}")
            print(f"  Duration: {transcript.get('duration')}s")
            print(f"  Segments: {len(transcript.get('segments', []))}")
            print()
            print("  First 5 segments:")
            for seg in transcript.get('segments', [])[:5]:
                print(f"  {seg['start']:.1f}-{seg['end']:.1f}: {seg['text'][:100]}")
            print()
            
            # Save transcript to file
            with open(f"transcript_{video_id}.json", "w") as f:
                json.dump(transcript, f, indent=2)
            print(f"  Transcript saved to transcript_{video_id}.json")
        else:
            print("  No transcript found!")
        print()
        
        # Step 5: Check clips
        print("Step 5: Checking clips...")
        clips_data = get_clips(video_id)
        clips = clips_data.get('clips', [])
        print(f"  Total clips: {len(clips)}")
        for clip in clips[:5]:
            print(f"  Clip {clip['id']}: score={clip['score']}, {clip['start_sec']:.1f}-{clip['end_sec']:.1f}s: {clip['title'][:60]}")
        print()
        
        # Step 6: Generate clips if none exist
        if len(clips) == 0:
            print("Step 6: Generating clips...")
            r = httpx.post(f"{BASE_URL}/videos/{video_id}/generate-clips", json={
                "duration": 45,
                "min_score": 60
            }, timeout=10)
            if r.status_code == 200:
                gen_job = r.json()
                print(f"  Generation job created: {gen_job['job_id']}")
                # Poll generation job
                try:
                    gen_job = poll_job(gen_job['job_id'], max_wait=300)
                    clips_data = get_clips(video_id)
                    clips = clips_data.get('clips', [])
                    print(f"  Generated {len(clips)} clips")
                    for clip in clips[:5]:
                        print(f"  Clip {clip['id']}: score={clip['score']}, {clip['start_sec']:.1f}-{clip['end_sec']:.1f}s: {clip['title'][:60]}")
                except Exception as e:
                    print(f"  Generation failed: {e}")
            else:
                print(f"  Failed to start generation: {r.status_code}")
            print()
    
    print("=" * 60)
    print("Test complete!")
    print("=" * 60)

if __name__ == "__main__":
    main()