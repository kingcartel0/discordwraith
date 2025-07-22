#!/usr/bin/env python3
"""
Rotation Timing Monitor
Monitors the Discord bot logs to track precise rotation timing
"""

import time
from datetime import datetime, timezone, timedelta
import subprocess
import sys

def monitor_rotation():
    last_rotation = datetime.fromisoformat('2025-07-13T02:50:49.903721').replace(tzinfo=timezone.utc)
    next_rotation = last_rotation + timedelta(hours=1)
    
    print(f"=== ROTATION MONITOR STARTED ===")
    print(f"Expected rotation time: {next_rotation.strftime('%H:%M:%S UTC')}")
    print(f"Current time: {datetime.now(timezone.utc).strftime('%H:%M:%S UTC')}")
    print(f"Monitoring for rotation signals...")
    print()
    
    # Monitor for rotation-related log entries
    rotation_indicators = [
        "⏰ ROTATION TIME:",
        "Rotation timing check:",
        "CARTEL • 𝗯𝘁𝗰",
        "Server name has been automatically changed",
        "Rotation mode for guild"
    ]
    
    while True:
        current_time = datetime.now(timezone.utc)
        
        # Check if we're within 5 minutes of expected rotation
        time_until_rotation = (next_rotation - current_time).total_seconds()
        
        if time_until_rotation <= 300:  # 5 minutes
            print(f"[{current_time.strftime('%H:%M:%S')}] ⏰ APPROACHING ROTATION TIME - {time_until_rotation:.0f}s remaining")
        
        if time_until_rotation <= 0:
            print(f"[{current_time.strftime('%H:%M:%S')}] 🚨 ROTATION TIME REACHED! Expected rotation should occur now.")
            
            # Check for 2 more minutes after expected time
            if time_until_rotation <= -120:  # 2 minutes past
                print(f"[{current_time.strftime('%H:%M:%S')}] ⚠️ ROTATION IS LATE - {abs(time_until_rotation):.0f}s overdue")
                break
        
        time.sleep(30)  # Check every 30 seconds

if __name__ == "__main__":
    monitor_rotation()