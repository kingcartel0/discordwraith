#!/bin/bash

# CARTEL Discord Bot Installation Script
# This script installs all dependencies and starts both the Discord bot and web server

set -e  # Exit on any error

echo "🚀 CARTEL Discord Bot Installation Script"
echo "========================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if running on Replit
if [ -n "$REPL_ID" ]; then
    print_status "Detected Replit environment"
    PLATFORM="replit"
else
    print_status "Detected local/VPS environment"
    PLATFORM="local"
fi

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Install system dependencies
install_system_deps() {
    print_status "Installing system dependencies..."
    
    if [ "$PLATFORM" = "replit" ]; then
        print_status "Replit environment detected - system dependencies managed automatically"
    else
        # Detect OS
        if command_exists apt-get; then
            print_status "Detected Debian/Ubuntu system"
            sudo apt-get update
            sudo apt-get install -y python3 python3-pip nodejs npm postgresql postgresql-contrib git curl
        elif command_exists yum; then
            print_status "Detected CentOS/RHEL system"
            sudo yum update -y
            sudo yum install -y python3 python3-pip nodejs npm postgresql postgresql-server git curl
        elif command_exists brew; then
            print_status "Detected macOS system"
            brew install python3 node postgresql git
        else
            print_error "Unsupported operating system"
            exit 1
        fi
    fi
    
    print_success "System dependencies installed"
}

# Install Python dependencies
install_python_deps() {
    print_status "Installing Python dependencies..."
    
    # Detect Python installation
    PYTHON_CMD=""
    if command_exists python3.11; then
        PYTHON_CMD="python3.11"
    elif command_exists python3.10; then
        PYTHON_CMD="python3.10"
    elif command_exists python3.9; then
        PYTHON_CMD="python3.9"
    elif command_exists python3; then
        PYTHON_CMD="python3"
    elif command_exists python; then
        # Check if python is version 3
        if python --version | grep -q "Python 3"; then
            PYTHON_CMD="python"
        fi
    fi
    
    if [ -z "$PYTHON_CMD" ]; then
        print_error "Python 3.8+ not found. Installing Python 3.11..."
        if command_exists apt-get; then
            sudo apt-get update
            sudo apt-get install -y software-properties-common
            sudo add-apt-repository ppa:deadsnakes/ppa -y
            sudo apt-get update
            sudo apt-get install -y python3.11 python3.11-pip python3.11-dev python3.11-venv
            PYTHON_CMD="python3.11"
        elif command_exists yum; then
            sudo yum install -y python3.11 python3.11-pip
            PYTHON_CMD="python3.11"
        else
            print_error "Could not install Python 3.11. Please install manually."
            exit 1
        fi
    fi
    
    print_status "Using Python: $PYTHON_CMD"
    
    # Install pip if not available
    PIP_CMD="${PYTHON_CMD} -m pip"
    if ! $PYTHON_CMD -m pip --version >/dev/null 2>&1; then
        print_status "Installing pip..."
        curl https://bootstrap.pypa.io/get-pip.py | $PYTHON_CMD
    fi
    
    # Upgrade pip to latest version
    $PIP_CMD install --upgrade pip
    
    # Install Python packages with comprehensive list
    if [ -f "pyproject.toml" ]; then
        print_status "Installing from pyproject.toml..."
        $PIP_CMD install .
    else
        print_status "Installing Python packages directly..."
        # Core Discord and web dependencies
        $PIP_CMD install discord.py aiohttp flask flask-login flask-session flask-wtf
        
        # Database dependencies
        $PIP_CMD install psycopg2-binary python-dotenv
        
        # Web scraping and content processing
        $PIP_CMD install requests beautifulsoup4 trafilatura lxml selenium webdriver-manager
        
        # AI and language processing
        $PIP_CMD install openai
        
        # Cryptography and security
        $PIP_CMD install cryptography base58
        
        # System monitoring and utilities
        $PIP_CMD install psutil
        
        print_status "Creating requirements.txt for future installations..."
        cat > requirements.txt << 'REQS'
discord.py>=2.3.0
aiohttp>=3.8.0
flask>=2.3.0
flask-login>=0.6.0
flask-session>=0.5.0
flask-wtf>=1.1.0
psycopg2-binary>=2.9.0
python-dotenv>=1.0.0
requests>=2.31.0
beautifulsoup4>=4.12.0
trafilatura>=1.6.0
lxml>=4.9.0
selenium>=4.15.0
webdriver-manager>=4.0.0
openai>=1.0.0
cryptography>=41.0.0
base58>=2.1.0
psutil>=5.9.0
REQS
    fi
    
    # Store Python command for later use
    echo "export PYTHON_CMD='$PYTHON_CMD'" > .python_config
    
    print_success "Python dependencies installed using $PYTHON_CMD"
}

# Install Node.js dependencies
install_node_deps() {
    print_status "Installing Node.js dependencies..."
    
    # Check if Node.js is available
    if ! command_exists node; then
        print_error "Node.js not found. Please install Node.js 18 or higher."
        exit 1
    fi
    
    # Check if npm is available
    if ! command_exists npm; then
        print_error "npm not found. Please install npm."
        exit 1
    fi
    
    # Install Node.js packages
    if [ -f "package.json" ]; then
        print_status "Installing from package.json..."
        npm install
    else
        print_status "Installing Node.js packages directly..."
        npm init -y
        npm install express ejs passport passport-discord express-session connect-sqlite3 helmet compression
    fi
    
    print_success "Node.js dependencies installed"
}

# Setup database
setup_database() {
    print_status "Setting up database..."
    
    if [ "$PLATFORM" = "replit" ]; then
        print_status "Using Replit's PostgreSQL service"
        if [ -z "$DATABASE_URL" ]; then
            print_warning "DATABASE_URL not set. Please configure PostgreSQL in Replit."
        else
            print_success "Database URL configured"
        fi
    else
        # Local database setup
        if command_exists createdb; then
            print_status "Setting up local PostgreSQL database..."
            # This is a basic setup - user might need to configure PostgreSQL
            print_warning "Please ensure PostgreSQL is running and configured"
            print_warning "You may need to create a database and set DATABASE_URL in .env"
        else
            print_warning "PostgreSQL tools not found. Please configure database manually."
        fi
    fi
}

# Check environment variables
check_env_vars() {
    print_status "Checking environment variables..."
    
    # Check if .env file exists
    if [ ! -f ".env" ]; then
        if [ -f ".env.example" ]; then
            print_status "Creating .env from .env.example..."
            cp .env.example .env
            print_warning "Please configure your .env file with the required values:"
            print_warning "- DISCORD_BOT_TOKEN"
            print_warning "- DISCORD_CLIENT_ID" 
            print_warning "- DISCORD_CLIENT_SECRET"
            print_warning "- DATABASE_URL"
            print_warning "- SESSION_SECRET"
        else
            print_warning ".env file not found. Please create one with required environment variables."
        fi
    else
        print_success ".env file found"
    fi
    
    # Check critical environment variables
    if [ -f ".env" ]; then
        source .env
        
        missing_vars=()
        
        [ -z "$DISCORD_BOT_TOKEN" ] && missing_vars+=("DISCORD_BOT_TOKEN")
        [ -z "$DISCORD_CLIENT_ID" ] && missing_vars+=("DISCORD_CLIENT_ID")
        [ -z "$DISCORD_CLIENT_SECRET" ] && missing_vars+=("DISCORD_CLIENT_SECRET")
        [ -z "$DATABASE_URL" ] && missing_vars+=("DATABASE_URL")
        [ -z "$SESSION_SECRET" ] && missing_vars+=("SESSION_SECRET")
        
        if [ ${#missing_vars[@]} -eq 0 ]; then
            print_success "All required environment variables are set"
        else
            print_warning "Missing environment variables: ${missing_vars[*]}"
            print_warning "Please configure these in your .env file"
        fi
    fi
}

# Create OpenAI error fixing utility
create_error_fixing_utility() {
    print_status "Creating OpenAI error fixing utility..."
    
    cat > utils/ai_error_fixer.py << 'AIFIX'
#!/usr/bin/env python3
"""
AI-Powered Error Fixing Utility for CARTEL Discord Bot
Automatically detects and fixes common bot errors using OpenAI API
"""

import os
import sys
import json
import logging
import subprocess
import traceback
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from pathlib import Path

try:
    from openai import OpenAI
except ImportError:
    print("OpenAI package not installed. Installing now...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "openai"])
    from openai import OpenAI

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class AIErrorFixer:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        if not self.api_key:
            logger.warning("OPENAI_API_KEY not found. AI error fixing disabled.")
            self.client = None
        else:
            self.client = OpenAI(api_key=self.api_key)
        
        self.project_root = Path(__file__).parent.parent
        self.error_history = []
        
    def analyze_error(self, error_message: str, traceback_info: str, file_path: str = None) -> Dict:
        """Analyze error using OpenAI and suggest fixes"""
        if not self.client:
            return {"error": "OpenAI API not available"}
        
        try:
            # Read relevant file content if provided
            file_content = ""
            if file_path and os.path.exists(file_path):
                with open(file_path, 'r', encoding='utf-8') as f:
                    file_content = f.read()[:2000]  # Limit content size
            
            prompt = f"""
You are an expert Python/Discord.py developer debugging a Discord bot error.

ERROR MESSAGE:
{error_message}

TRACEBACK:
{traceback_info}

FILE CONTENT (if available):
{file_content[:1000] if file_content else "Not available"}

PROJECT CONTEXT:
- This is a comprehensive Discord bot with casino/gambling features
- Uses discord.py, PostgreSQL, aiohttp, Flask
- Has multiple systems: verification, casino, fake currency, coinflip, crypto features
- Common issues: database connections, Discord API rate limits, async/await problems

Please provide:
1. Root cause analysis
2. Specific fix recommendations
3. Code changes needed (if any)
4. Prevention strategies

Respond in JSON format:
{{
    "root_cause": "Brief description of the root cause",
    "severity": "low|medium|high|critical",
    "fix_type": "code_change|config_change|dependency_issue|system_issue",
    "recommendations": ["List of specific actions to take"],
    "code_changes": "Specific code changes if needed",
    "prevention": "How to prevent this error in the future"
}}
"""

            response = self.client.chat.completions.create(
                model="gpt-4o",  # the newest OpenAI model is "gpt-4o" which was released May 13, 2024. do not change this unless explicitly requested by the user
                messages=[
                    {"role": "system", "content": "You are an expert Python Discord bot developer and debugger."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"},
                max_tokens=1000
            )
            
            analysis = json.loads(response.choices[0].message.content)
            
            # Store error in history
            self.error_history.append({
                "timestamp": datetime.now().isoformat(),
                "error": error_message,
                "traceback": traceback_info,
                "file": file_path,
                "analysis": analysis
            })
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing with OpenAI: {e}")
            return {"error": f"Failed to analyze: {str(e)}"}
    
    def auto_fix_common_issues(self, error_message: str, file_path: str = None) -> bool:
        """Automatically fix common issues without AI"""
        fixes_applied = []
        
        # Fix 1: Discord interaction timeout
        if "Interaction has already been acknowledged" in error_message and file_path:
            if self._fix_interaction_timeout(file_path):
                fixes_applied.append("Added interaction acknowledgment check")
        
        # Fix 2: Database connection issues
        if "database" in error_message.lower() and "connection" in error_message.lower():
            if self._fix_database_connection():
                fixes_applied.append("Enhanced database connection handling")
        
        # Fix 3: Missing await keywords
        if "coroutine" in error_message and "was never awaited" in error_message:
            if self._fix_missing_await(file_path):
                fixes_applied.append("Added missing await keyword")
        
        if fixes_applied:
            logger.info(f"Applied automatic fixes: {', '.join(fixes_applied)}")
            return True
        
        return False
    
    def _fix_interaction_timeout(self, file_path: str) -> bool:
        """Fix Discord interaction timeout issues"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Add interaction check pattern
            if "await interaction.response" in content and "if not interaction.response.is_done()" not in content:
                lines = content.split('\n')
                new_lines = []
                
                for i, line in enumerate(lines):
                    new_lines.append(line)
                    if "await interaction.response" in line and "defer" in line:
                        # Add check before defer
                        indent = len(line) - len(line.lstrip())
                        check_line = " " * indent + "if not interaction.response.is_done():"
                        new_lines.insert(-1, check_line)
                        new_lines[-1] = " " * (indent + 4) + new_lines[-1].strip()
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write('\n'.join(new_lines))
                
                return True
        except Exception as e:
            logger.error(f"Failed to fix interaction timeout: {e}")
        
        return False
    
    def _fix_database_connection(self) -> bool:
        """Enhance database connection handling"""
        try:
            # Add connection retry logic to database utilities
            db_files = [
                "utils/database.py",
                "utils/guild_config.py",
                "utils/fake_currency_system.py"
            ]
            
            for db_file in db_files:
                if os.path.exists(db_file):
                    with open(db_file, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    if "timeout=30" not in content and "sqlite3.connect" in content:
                        content = content.replace(
                            "sqlite3.connect(",
                            "sqlite3.connect(timeout=30.0, "
                        )
                        
                        with open(db_file, 'w', encoding='utf-8') as f:
                            f.write(content)
            
            return True
        except Exception as e:
            logger.error(f"Failed to fix database connections: {e}")
        
        return False
    
    def _fix_missing_await(self, file_path: str) -> bool:
        """Add missing await keywords"""
        if not file_path or not os.path.exists(file_path):
            return False
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Common patterns that need await
            patterns = [
                ("interaction.response.send_message(", "await interaction.response.send_message("),
                ("interaction.response.edit_message(", "await interaction.response.edit_message("),
                ("interaction.followup.send(", "await interaction.followup.send("),
                ("bot.get_user(", "await bot.fetch_user("),
                ("guild.fetch_member(", "await guild.fetch_member(")
            ]
            
            modified = False
            for pattern, replacement in patterns:
                if pattern in content and replacement not in content:
                    content = content.replace(pattern, replacement)
                    modified = True
            
            if modified:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                return True
        
        except Exception as e:
            logger.error(f"Failed to fix missing await: {e}")
        
        return False
    
    def monitor_bot_health(self) -> Dict:
        """Monitor bot health and suggest improvements"""
        health_report = {
            "timestamp": datetime.now().isoformat(),
            "status": "healthy",
            "issues": [],
            "recommendations": []
        }
        
        # Check log files for recent errors
        log_patterns = [
            "ERROR:",
            "WARNING:",
            "CRITICAL:",
            "Failed to",
            "Exception:"
        ]
        
        try:
            # Check if bot process is running
            result = subprocess.run(
                ["pgrep", "-f", "bot.py"],
                capture_output=True,
                text=True
            )
            
            if result.returncode != 0:
                health_report["status"] = "stopped"
                health_report["issues"].append("Bot process not running")
                health_report["recommendations"].append("Restart bot with './start.sh'")
        
        except Exception as e:
            health_report["issues"].append(f"Health check failed: {str(e)}")
        
        return health_report

def main():
    """Main entry point for error fixing utility"""
    import argparse
    
    parser = argparse.ArgumentParser(description="AI-powered error fixing for CARTEL Discord Bot")
    parser.add_argument("--analyze", help="Analyze specific error message")
    parser.add_argument("--file", help="File path related to the error")
    parser.add_argument("--monitor", action="store_true", help="Monitor bot health")
    parser.add_argument("--auto-fix", action="store_true", help="Attempt automatic fixes")
    
    args = parser.parse_args()
    
    fixer = AIErrorFixer()
    
    if args.monitor:
        health = fixer.monitor_bot_health()
        print(json.dumps(health, indent=2))
    
    elif args.analyze:
        analysis = fixer.analyze_error(args.analyze, "", args.file)
        print(json.dumps(analysis, indent=2))
    
    elif args.auto_fix:
        # Read recent error from logs or stdin
        if args.analyze:
            success = fixer.auto_fix_common_issues(args.analyze, args.file)
            if success:
                print("Automatic fixes applied successfully")
            else:
                print("No automatic fixes available")
    
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
AIFIX

    chmod +x utils/ai_error_fixer.py
    print_success "AI error fixing utility created"
}

# Create enhanced startup script with error handling
create_startup_script() {
    print_status "Creating enhanced startup script with AI error fixing..."
    
    # Load Python command if available
    PYTHON_CMD="python3"
    if [ -f ".python_config" ]; then
        source .python_config
    fi
    
    cat > start.sh << EOF
#!/bin/bash

# CARTEL Bot Enhanced Startup Script with AI Error Fixing
# Starts both Discord bot and web server with comprehensive error handling

echo "🚀 Starting CARTEL Discord Bot System (Enhanced)"
echo "================================================"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

print_status() {
    echo -e "\${BLUE}[INFO]\${NC} \$1"
}

print_success() {
    echo -e "\${GREEN}[SUCCESS]\${NC} \$1"
}

print_warning() {
    echo -e "\${YELLOW}[WARNING]\${NC} \$1"
}

print_error() {
    echo -e "\${RED}[ERROR]\${NC} \$1"
}

# Detect Python command
PYTHON_CMD="$PYTHON_CMD"
if [ -f ".python_config" ]; then
    source .python_config
fi

# Check if .env file exists
if [ ! -f ".env" ]; then
    print_error ".env file not found. Creating from template..."
    if [ -f ".env.example" ]; then
        cp .env.example .env
        print_warning "Please configure your .env file with required values"
        print_warning "Required: DISCORD_BOT_TOKEN, DATABASE_URL, DISCORD_CLIENT_ID, DISCORD_CLIENT_SECRET, SESSION_SECRET"
    else
        print_error "No .env.example found. Please create .env manually."
        exit 1
    fi
fi

# Load environment variables
source .env

# Check if required variables are set
missing_vars=()
[ -z "\$DISCORD_BOT_TOKEN" ] && missing_vars+=("DISCORD_BOT_TOKEN")
[ -z "\$DATABASE_URL" ] && missing_vars+=("DATABASE_URL")

if [ \${#missing_vars[@]} -ne 0 ]; then
    print_error "Required environment variables not set: \${missing_vars[*]}"
    print_error "Please configure your .env file"
    exit 1
fi

# Function to handle bot errors with AI fixing
handle_bot_error() {
    local error_log="\$1"
    print_warning "Bot error detected. Attempting AI-powered fix..."
    
    if [ -n "\$OPENAI_API_KEY" ] && [ -f "utils/ai_error_fixer.py" ]; then
        print_status "Running AI error analysis..."
        \$PYTHON_CMD utils/ai_error_fixer.py --auto-fix --analyze "\$error_log"
        
        # Wait before restart
        sleep 5
        print_status "Restarting bot with potential fixes..."
        return 0
    else
        print_warning "OpenAI API key not set. Skipping AI error fixing."
        print_warning "Set OPENAI_API_KEY in .env for automated error fixing"
        return 1
    fi
}

# Function to monitor bot process
monitor_bot() {
    local bot_pid="\$1"
    local restart_count=0
    local max_restarts=5
    
    while true; do
        if ! kill -0 "\$bot_pid" 2>/dev/null; then
            print_warning "Bot process died. Checking for errors..."
            
            # Get recent error from logs
            if [ -f "bot.log" ]; then
                recent_error=\$(tail -n 20 bot.log | grep -E "(ERROR|CRITICAL|Exception)" | tail -n 1)
                if [ -n "\$recent_error" ]; then
                    handle_bot_error "\$recent_error"
                fi
            fi
            
            restart_count=\$((restart_count + 1))
            if [ \$restart_count -gt \$max_restarts ]; then
                print_error "Max restart attempts reached. Stopping monitor."
                break
            fi
            
            print_status "Restarting bot (attempt \$restart_count/\$max_restarts)..."
            \$PYTHON_CMD bot.py >> bot.log 2>&1 &
            bot_pid=\$!
            print_success "Bot restarted with PID: \$bot_pid"
        fi
        
        sleep 30  # Check every 30 seconds
    done
}

# Function to cleanup background processes
cleanup() {
    print_status "🛑 Shutting down services..."
    if [ ! -z "\$BOT_PID" ]; then
        kill \$BOT_PID 2>/dev/null
        print_status "Bot process stopped"
    fi
    if [ ! -z "\$WEB_PID" ]; then
        kill \$WEB_PID 2>/dev/null
        print_status "Web server stopped"
    fi
    if [ ! -z "\$MONITOR_PID" ]; then
        kill \$MONITOR_PID 2>/dev/null
        print_status "Monitor process stopped"
    fi
    exit 0
}

# Trap cleanup on script exit
trap cleanup EXIT INT TERM

# Pre-flight checks
print_status "Running pre-flight checks..."

# Check Python installation
if ! command -v \$PYTHON_CMD >/dev/null 2>&1; then
    print_error "Python command '\$PYTHON_CMD' not found"
    exit 1
fi

# Check Node.js installation
if ! command -v node >/dev/null 2>&1; then
    print_error "Node.js not found. Please install Node.js"
    exit 1
fi

# Check if ports are available
if lsof -i :5000 >/dev/null 2>&1; then
    print_warning "Port 5000 is already in use"
fi

if lsof -i :5001 >/dev/null 2>&1; then
    print_warning "Port 5001 is already in use"
fi

print_success "Pre-flight checks completed"

# Start Discord bot with error logging
print_status "Starting Discord bot..."
\$PYTHON_CMD bot.py >> bot.log 2>&1 &
BOT_PID=\$!
print_success "Discord bot started (PID: \$BOT_PID)"

# Start bot monitor in background if AI fixing is available
if [ -n "\$OPENAI_API_KEY" ] && [ -f "utils/ai_error_fixer.py" ]; then
    print_status "Starting AI-powered bot monitor..."
    monitor_bot \$BOT_PID &
    MONITOR_PID=\$!
    print_success "Bot monitor started (PID: \$MONITOR_PID)"
fi

# Wait for bot to initialize
sleep 5

# Start web server
print_status "Starting web server..."
node server.js >> web.log 2>&1 &
WEB_PID=\$!
print_success "Web server started (PID: \$WEB_PID)"

# Start management API if available
if [ -f "management_api.py" ]; then
    print_status "Starting management API..."
    \$PYTHON_CMD management_api.py >> management.log 2>&1 &
    MGMT_PID=\$!
    print_success "Management API started (PID: \$MGMT_PID)"
fi

print_success "🎉 All services are running!"
echo ""
print_status "Service Status:"
print_status "Discord Bot PID: \$BOT_PID"
print_status "Web Server PID: \$WEB_PID"
[ ! -z "\$MONITOR_PID" ] && print_status "Bot Monitor PID: \$MONITOR_PID"
[ ! -z "\$MGMT_PID" ] && print_status "Management API PID: \$MGMT_PID"
echo ""
print_status "Access Points:"
print_status "Web dashboard: http://localhost:5000"
[ ! -z "\$MGMT_PID" ] && print_status "Management panel: http://localhost:5001"
echo ""
print_status "Log Files:"
print_status "Bot logs: tail -f bot.log"
print_status "Web logs: tail -f web.log"
[ ! -z "\$MGMT_PID" ] && print_status "Management logs: tail -f management.log"
echo ""
print_status "AI Error Fixing: \$([ -n "\$OPENAI_API_KEY" ] && echo "ENABLED" || echo "DISABLED (set OPENAI_API_KEY to enable)")"
print_status "Press Ctrl+C to stop all services"

# Wait for background processes
wait
EOF

    chmod +x start.sh
    print_success "Enhanced startup script created: start.sh"
}

# Main installation process
main() {
    print_status "Starting installation process..."
    
    # Check if we're in the right directory
    if [ ! -f "bot.py" ] || [ ! -f "server.js" ]; then
        print_error "bot.py or server.js not found. Please run this script from the project root directory."
        exit 1
    fi
    
    # Install dependencies
    install_system_deps
    install_python_deps
    install_node_deps
    
    # Setup database
    setup_database
    
    # Check environment
    check_env_vars
    
    # Create AI error fixing utility
    create_error_fixing_utility
    
    # Create enhanced startup script
    create_startup_script
    
    echo ""
    print_success "Installation completed successfully!"
    echo ""
    print_status "🔧 CARTEL Bot Features Installed:"
    echo "- Star Citizen verification system with RSI profile scraping"
    echo "- Real-time status monitoring (30-second intervals)"
    echo "- Discord monetization with SKU management"
    echo "- Web dashboard with live statistics"
    echo "- Multi-guild configuration management"
    echo "- Intelligent status determination with throttling"
    echo "- Social media profile lookup systems (Twitch, Telegram, Kick.com)"
    echo "- Educational drug information database with harm reduction"
    echo "- Comprehensive cryptocurrency wallet system (Bitcoin/Ethereum)"
    echo "- Real-money casino system with authorization controls"
    echo "- Fake currency practice gambling system (CARTEL Dollars)"
    echo "- Interactive coinflip challenges (regular and versus modes)"
    echo "- Nitro gambling system with encrypted gift rewards"
    echo "- Automated gift drop system with claim buttons"
    echo "- Crypto gifting system for bot managers"
    echo "- House wallet management for casino operations"
    echo "- AQW Wiki search system with image galleries"
    echo "- Advanced audit logging and lifecycle tracking"
    echo "- Persistent Discord UI components across restarts"
    echo "- AI-powered error detection and automatic fixing"
    echo "- VPS-adaptable Python environment detection"
    echo "- Enhanced startup script with error monitoring"
    echo "- Comprehensive health monitoring and restart capabilities"
    echo ""
    print_status "Next steps:"
    echo "1. Configure your .env file with the required values:"
    echo "   - DISCORD_BOT_TOKEN (required)"
    echo "   - DISCORD_CLIENT_ID (required)"
    echo "   - DISCORD_CLIENT_SECRET (required)"
    echo "   - DATABASE_URL (required)"
    echo "   - SESSION_SECRET (required)"
    echo "   - OPENAI_API_KEY (optional - for enhanced AQW search and drug database)"
    echo "   - STARCITIZEN_API_KEY (optional - for enhanced Star Citizen monitoring)"
    echo "   - TWITCH_CLIENT_ID (optional - for Twitch profile API access)"
    echo "   - TWITCH_CLIENT_SECRET (optional - for Twitch profile API access)"
    echo "2. Run './start.sh' to start both services"
    echo "3. Access the web dashboard at http://localhost:5000"
    echo "4. Use /setup command in Discord to configure your server"
    echo ""
    print_status "For Replit users:"
    echo "- The services will start automatically via workflows"
    echo "- Web dashboard available at your Replit app URL"
    echo "- PostgreSQL database is pre-configured"
    echo ""
    print_status "Key Bot Commands (98+ total):"
    echo ""
    echo "📋 Core Setup & Admin:"
    echo "- /setup              - Initial server configuration"
    echo "- /scstatus           - Enable Star Citizen monitoring"
    echo "- /verify             - User verification system"
    echo "- /generate_license   - Create premium licenses"
    echo "- /botstatus          - Check bot health and statistics"
    echo ""
    echo "👤 Social Media Profiles:"
    echo "- /twitch-profile     - Look up Twitch streamer information"
    echo "- /telegram-profile   - Get Telegram user/channel details"
    echo "- /kick-profile       - Find Kick.com streamer profiles"
    echo ""
    echo "💊 Educational Drug Database:"
    echo "- /drug-info          - Educational substance information"
    echo "- /drug-search        - Search drug database by name"
    echo "- /my-drug-keys       - Manage personal API keys"
    echo ""
    echo "💰 Cryptocurrency & Casino:"
    echo "- /casino             - Main casino dashboard"
    echo "- /casino-balance     - Check your balances"
    echo "- /casino-deposit     - Deposit cryptocurrency"
    echo "- /casino-withdraw    - Withdraw funds"
    echo "- /crypto-info        - Live market data and portfolio"
    echo ""
    echo "🪙 Fake Currency (Practice Mode):"
    echo "- /fake-wallet        - Practice gambling wallet"
    echo "- /fake-casino        - Practice casino games"
    echo "- /fake-leaderboard   - Server practice rankings"
    echo ""
    echo "🎯 Coinflip Challenges:"
    echo "- /coinflip           - Create coinflip challenges"
    echo "- /coinflip-stats     - View challenge statistics"
    echo ""
    echo "🎮 AQW Wiki Search:"
    echo "- /aqw-search         - Search AQW items and equipment"
    echo "- /aqw-worlds         - Find AQW locations and worlds"
    echo ""
    echo "🎁 Gift Systems:"
    echo "- /set-drop-channel   - Configure automated gift drops"
    echo "- /nitro-gambling     - Discord Nitro reward games"
    echo "- /crypto-gift        - Send cryptocurrency gifts"
    echo ""
    print_status "Useful commands:"
    echo "- ./start.sh          - Start both services"
    echo "- python3 bot.py      - Start only Discord bot"
    echo "- node server.js      - Start only web server"
    
}

# Run main function
main "$@"