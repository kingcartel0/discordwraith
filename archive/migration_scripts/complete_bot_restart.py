#!/usr/bin/env python3
"""
Complete Bot Restart with New Credentials
Forces the main bot to use the new token by updating environment and restarting
"""

import os
import subprocess
import signal
import time
import psutil
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def kill_bot_processes():
    """Kill all bot.py processes"""
    killed_count = 0
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            if 'python' in proc.info['name'].lower():
                cmdline = ' '.join(proc.info['cmdline'] or [])
                if 'bot.py' in cmdline:
                    logger.info(f"Killing bot process PID {proc.info['pid']}")
                    proc.kill()
                    killed_count += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    
    logger.info(f"Killed {killed_count} bot processes")
    return killed_count > 0

def update_environment():
    """Update .env file with new token"""
    env_content = """# Discord Bot Configuration
DISCORD_BOT_TOKEN=OTIzMjQzMTY1MDkwMTk3NTgy.GMFF5a.DltAJWd53F9x57uMgeYhAjhM8qPdvTc4L-uIgI
DISCORD_CLIENT_ID=923243165090197582
DISCORD_CLIENT_SECRET=oFbvdCwslFMkM1bubkeoG0I2k6hxRgpP

# Star Citizen Organization Configuration
SC_ORGANIZATION=CARTEL
VERIFIED_ROLE_NAME=Verified

# Database Configuration (required for PostgreSQL)
DATABASE_URL=postgresql://neondb_owner:npg_EX3Wp4vhTJdLJxMmJUrpnHKjON9A6TdB@ep-frosty-block-adfq3iey.c-2.us-east-1.aws.neon.tech/neondb?sslmode=require

# MongoDB Configuration
MONGODB_URI=mongodb://localhost:27017/
MONGODB_DATABASE=discord_bot
DB_FILE=verified_users.db

# Web Server Configuration
SESSION_SECRET=cartel_bot_session_secret_key_2025_secure_random_string

# Optional: If you want to use a different request timeout (seconds)
# REQUEST_TIMEOUT=30"""

    with open('.env', 'w') as f:
        f.write(env_content)
    
    logger.info("Updated .env file with new credentials")

def main():
    """Main function to restart bot with new credentials"""
    logger.info("Starting complete bot restart process...")
    
    # Step 1: Update environment file
    update_environment()
    
    # Step 2: Kill existing bot processes
    if kill_bot_processes():
        logger.info("Waiting 5 seconds for processes to terminate...")
        time.sleep(5)
    
    # Step 3: Clear environment variables
    os.environ.pop('DISCORD_BOT_TOKEN', None)
    logger.info("Cleared cached environment variables")
    
    # Step 4: Start new bot process
    try:
        logger.info("Starting bot with new credentials...")
        subprocess.Popen(['python3', 'bot.py'], 
                        stdout=subprocess.PIPE, 
                        stderr=subprocess.PIPE)
        logger.info("Bot restart initiated")
        
        # Wait a bit and check if it started
        time.sleep(10)
        
        # Check if bot is running
        bot_running = False
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                if 'python' in proc.info['name'].lower():
                    cmdline = ' '.join(proc.info['cmdline'] or [])
                    if 'bot.py' in cmdline:
                        logger.info(f"Bot is running with PID {proc.info['pid']}")
                        bot_running = True
                        break
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        
        if bot_running:
            logger.info("✅ Bot restart successful!")
            logger.info("The bot should now be using the new token.")
            logger.info("Check Discord for slash commands by typing /")
        else:
            logger.warning("Bot process not detected. Check for errors.")
            
    except Exception as e:
        logger.error(f"Failed to start bot: {e}")

if __name__ == "__main__":
    main()