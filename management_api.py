#!/usr/bin/env python3
"""
CARTEL Bot Management API
Provides REST API endpoints for the management panel with Discord OAuth2 authentication
"""

import os
import json
from utils.json_helper import safe_json_dumps
import time
import psutil
import sqlite3
import subprocess
import asyncio
from datetime import datetime
from pathlib import Path
from flask import Flask, jsonify, request, session, redirect, url_for
from flask_session import Session
import requests
from functools import wraps

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.environ.get('SESSION_SECRET', 'fallback-secret-key')

# Session configuration
app.config['SESSION_TYPE'] = 'filesystem'
app.config['SESSION_PERMANENT'] = False
app.config['SESSION_USE_SIGNER'] = True
app.config['SESSION_FILE_DIR'] = './flask_sessions'
Session(app)

# Discord OAuth2 configuration
DISCORD_CLIENT_ID = os.environ.get('DISCORD_CLIENT_ID')
DISCORD_CLIENT_SECRET = os.environ.get('DISCORD_CLIENT_SECRET')
DISCORD_REDIRECT_URI = f"{os.environ.get('REPL_URL', 'http://localhost:5000')}/auth/discord/callback"

# Bot manager IDs (load from database)
BOT_MANAGERS = []

class ManagementAPI:
    def __init__(self):
        self.bot_process = None
        self.start_time = time.time()
        self.load_bot_managers()
        
    def load_bot_managers(self):
        """Load bot manager IDs from database"""
        global BOT_MANAGERS
        try:
            # Try to get from bot.py's database
            import bot
            if hasattr(bot, 'BOT_MANAGERS'):
                BOT_MANAGERS = bot.BOT_MANAGERS
            else:
                # Fallback to hardcoded manager ID
                BOT_MANAGERS = ['1361945247331913850']  # Default bot manager
        except:
            BOT_MANAGERS = ['1361945247331913850']  # Fallback
    
    def is_bot_manager(self, user_id):
        """Check if user ID is a bot manager"""
        return str(user_id) in BOT_MANAGERS
    
    def get_bot_status(self):
        """Get current bot process status"""
        try:
            # Check if bot.py process is running
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                if 'python' in proc.info['name'].lower():
                    cmdline = ' '.join(proc.info['cmdline'] or [])
                    if 'bot.py' in cmdline:
                        return {
                            'status': 'running',
                            'pid': proc.info['pid'],
                            'memory': proc.memory_info().rss / 1024 / 1024,  # MB
                            'cpu': proc.cpu_percent()
                        }
            return {'status': 'stopped', 'pid': None, 'memory': 0, 'cpu': 0}
        except Exception as e:
            return {'status': 'unknown', 'error': str(e)}
    
    def get_system_stats(self):
        """Get system statistics"""
        try:
            # Get guild count from database
            guild_count = 0
            try:
                conn = sqlite3.connect('sessions.db')
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM guild_configs")
                guild_count = cursor.fetchone()[0]
                conn.close()
            except:
                guild_count = "Unknown"
            
            # Get database status
            db_status = "Connected"
            try:
                import psycopg2
                conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
                conn.close()
            except:
                db_status = "SQLite Fallback"
            
            return {
                'botStatus': self.get_bot_status()['status'],
                'guildCount': guild_count,
                'uptime': int(time.time() - self.start_time),
                'dbStatus': db_status
            }
        except Exception as e:
            return {'error': str(e)}
    
    def start_bot(self):
        """Start the Discord bot process"""
        try:
            if self.get_bot_status()['status'] == 'running':
                return {'success': False, 'error': 'Bot is already running'}
            
            # Start bot process
            process = subprocess.Popen(
                ['python', 'bot.py'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            # Wait a moment to check if it started successfully
            time.sleep(2)
            if process.poll() is None:
                return {'success': True, 'pid': process.pid}
            else:
                return {'success': False, 'error': 'Bot failed to start'}
                
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def stop_bot(self):
        """Stop the Discord bot process"""
        try:
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                if 'python' in proc.info['name'].lower():
                    cmdline = ' '.join(proc.info['cmdline'] or [])
                    if 'bot.py' in cmdline:
                        proc.terminate()
                        proc.wait(timeout=10)
                        return {'success': True}
            
            return {'success': False, 'error': 'Bot process not found'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def save_env_config(self, config):
        """Save environment configuration"""
        try:
            env_file = Path('.env')
            env_vars = {}
            
            # Read existing .env file
            if env_file.exists():
                with open(env_file, 'r') as f:
                    for line in f:
                        if '=' in line and not line.startswith('#'):
                            key, value = line.strip().split('=', 1)
                            env_vars[key] = value
            
            # Update with new config
            for key, value in config.items():
                if value:  # Only update non-empty values
                    env_key = key.upper().replace('-', '_')
                    env_vars[env_key] = value
            
            # Write back to .env file
            with open(env_file, 'w') as f:
                for key, value in env_vars.items():
                    f.write(f"{key}={value}\n")
            
            return {'success': True}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def get_recent_logs(self, lines=50):
        """Get recent bot logs"""
        try:
            logs = []
            
            # Try to read from bot log file if it exists
            log_files = ['bot.log', 'discord.log']
            for log_file in log_files:
                if os.path.exists(log_file):
                    with open(log_file, 'r') as f:
                        file_logs = f.readlines()[-lines:]
                        for log in file_logs:
                            logs.append({
                                'timestamp': datetime.now().strftime('%H:%M:%S'),
                                'level': 'info',
                                'message': log.strip()
                            })
                    break
            
            # If no log files, return system status
            if not logs:
                logs = [
                    {
                        'timestamp': datetime.now().strftime('%H:%M:%S'),
                        'level': 'info',
                        'message': 'Bot management API started'
                    },
                    {
                        'timestamp': datetime.now().strftime('%H:%M:%S'),
                        'level': 'info',
                        'message': f"Bot status: {self.get_bot_status()['status']}"
                    }
                ]
            
            return {'success': True, 'logs': logs}
        except Exception as e:
            return {'success': False, 'error': str(e)}

# Initialize management API
management = ManagementAPI()

def require_auth(f):
    """Decorator to require authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            return jsonify({'error': 'Authentication required'}), 401
        return f(*args, **kwargs)
    return decorated_function

def require_bot_manager(f):
    """Decorator to require bot manager permissions"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            return jsonify({'error': 'Authentication required'}), 401
        
        user_id = session['user'].get('id')
        if not management.is_bot_manager(user_id):
            return jsonify({'error': 'Bot manager access required'}), 403
        
        return f(*args, **kwargs)
    return decorated_function

# Authentication routes
@app.route('/auth/discord')
def discord_login():
    """Redirect to Discord OAuth2"""
    scope = 'identify'
    discord_auth_url = f"https://discord.com/api/oauth2/authorize?client_id={DISCORD_CLIENT_ID}&redirect_uri={DISCORD_REDIRECT_URI}&response_type=code&scope={scope}"
    return redirect(discord_auth_url)

@app.route('/auth/discord/callback')
def discord_callback():
    """Handle Discord OAuth2 callback"""
    code = request.args.get('code')
    if not code:
        return jsonify({'error': 'No authorization code provided'}), 400
    
    try:
        # Exchange code for access token
        token_data = {
            'client_id': DISCORD_CLIENT_ID,
            'client_secret': DISCORD_CLIENT_SECRET,
            'grant_type': 'authorization_code',
            'code': code,
            'redirect_uri': DISCORD_REDIRECT_URI
        }
        
        token_response = requests.post('https://discord.com/api/oauth2/token', data=token_data)
        token_json = token_response.json()
        
        if 'access_token' not in token_json:
            return jsonify({'error': 'Failed to get access token'}), 400
        
        access_token = token_json['access_token']
        
        # Get user info
        headers = {'Authorization': f'Bearer {access_token}'}
        user_response = requests.get('https://discord.com/api/users/@me', headers=headers)
        user_data = user_response.json()
        
        # Store user in session
        session['user'] = user_data
        session['access_token'] = access_token
        
        # Redirect to management panel
        return redirect('/')
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/auth/logout')
def logout():
    """Logout user"""
    session.clear()
    return redirect('/')

# API routes
@app.route('/api/auth/check')
@require_auth
def check_auth():
    """Check authentication status"""
    user = session.get('user', {})
    user_id = user.get('id')
    is_bot_manager = management.is_bot_manager(user_id)
    
    return jsonify({
        'authenticated': True,
        'user': user,
        'isBotManager': is_bot_manager,
        'permissions': ['read'] + (['manage'] if is_bot_manager else [])
    })

@app.route('/api/status/dashboard')
@require_bot_manager
def dashboard_status():
    """Get dashboard status data"""
    stats = management.get_system_stats()
    services = {
        'discord': {'status': 'Online'},
        'web': {'status': 'Online'},
        'db': {'status': 'Connected'},
        'sc': {'status': 'Active'}
    }
    
    return jsonify({
        'success': True,
        'stats': stats,
        'services': services
    })

@app.route('/api/bot/start', methods=['POST'])
@require_bot_manager
def start_bot():
    """Start the Discord bot"""
    result = management.start_bot()
    return jsonify(result)

@app.route('/api/bot/stop', methods=['POST'])
@require_bot_manager
def stop_bot():
    """Stop the Discord bot"""
    result = management.stop_bot()
    return jsonify(result)

@app.route('/api/bot/restart', methods=['POST'])
@require_bot_manager
def restart_bot():
    """Restart the Discord bot"""
    stop_result = management.stop_bot()
    if stop_result['success']:
        time.sleep(3)  # Wait before restart
        start_result = management.start_bot()
        return jsonify(start_result)
    return jsonify(stop_result)

@app.route('/api/bot/status')
@require_bot_manager
def bot_status():
    """Get bot process status"""
    status = management.get_bot_status()
    return jsonify({'success': True, 'status': status})

@app.route('/api/config/bot', methods=['POST'])
@require_bot_manager
def save_bot_config():
    """Save bot configuration"""
    config = request.json
    result = management.save_env_config(config)
    return jsonify(result)

@app.route('/api/config/secrets', methods=['POST'])
@require_bot_manager
def save_secrets():
    """Save API secrets"""
    secrets = request.json
    # Convert to environment variable format
    env_config = {}
    if secrets.get('openaiKey'):
        env_config['OPENAI_API_KEY'] = secrets['openaiKey']
    if secrets.get('twitchClientId'):
        env_config['TWITCH_CLIENT_ID'] = secrets['twitchClientId']
    if secrets.get('twitchClientSecret'):
        env_config['TWITCH_CLIENT_SECRET'] = secrets['twitchClientSecret']
    if secrets.get('starcitizenKey'):
        env_config['STARCITIZEN_API_KEY'] = secrets['starcitizenKey']
    if secrets.get('coingeckoKey'):
        env_config['COINGECKO_API_KEY'] = secrets['coingeckoKey']
    
    result = management.save_env_config(env_config)
    return jsonify(result)

@app.route('/api/config/database', methods=['POST'])
@require_bot_manager
def save_database_config():
    """Save database configuration"""
    db_config = request.json
    env_config = {}
    
    if db_config.get('db-url'):
        env_config['DATABASE_URL'] = db_config['db-url']
    else:
        # Build URL from components
        host = db_config.get('db-host', 'localhost')
        port = db_config.get('db-port', '5432')
        name = db_config.get('db-name', 'cartel_bot')
        user = db_config.get('db-user', 'postgres')
        password = db_config.get('db-password', '')
        
        if all([host, port, name, user]):
            env_config['DATABASE_URL'] = f"postgresql://{user}:{password}@{host}:{port}/{name}"
    
    result = management.save_env_config(env_config)
    return jsonify(result)

@app.route('/api/logs/recent')
@require_bot_manager
def get_recent_logs():
    """Get recent bot logs"""
    result = management.get_recent_logs()
    return jsonify(result)

@app.route('/api/system/execute', methods=['POST'])
@require_bot_manager
def execute_command():
    """Execute system command"""
    try:
        command = request.json.get('command', '')
        if not command:
            return jsonify({'success': False, 'error': 'No command provided'})
        
        # Security: Only allow specific commands
        allowed_commands = [
            'python bot.py',
            'pip install',
            'python -m pip install',
            'git pull',
            'ls',
            'pwd',
            'ps aux | grep bot',
            'systemctl status',
            'df -h',
            'free -h'
        ]
        
        if not any(command.startswith(cmd) for cmd in allowed_commands):
            return jsonify({'success': False, 'error': 'Command not allowed'})
        
        # Execute command
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        output = result.stdout if result.stdout else result.stderr
        return jsonify({
            'success': result.returncode == 0,
            'output': output,
            'returncode': result.returncode
        })
        
    except subprocess.TimeoutExpired:
        return jsonify({'success': False, 'error': 'Command timed out'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

# Main route
@app.route('/')
def index():
    """Serve management panel"""
    return open('management.html').read()

@app.route('/management.js')
def serve_js():
    """Serve management JavaScript"""
    return open('management.js').read(), 200, {'Content-Type': 'application/javascript'}

if __name__ == '__main__':
    # Create flask sessions directory
    os.makedirs('./flask_sessions', exist_ok=True)
    
    # Start the management API server
    print("Starting CARTEL Bot Management API...")
    print(f"Discord OAuth2 redirect URI: {DISCORD_REDIRECT_URI}")
    print("Management panel available at: http://localhost:5002")
    
    app.run(
        host='0.0.0.0',
        port=5002,
        debug=False,
        threaded=True
    )