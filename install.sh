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
    
    # Check if Python 3 is available
    if ! command_exists python3; then
        print_error "Python 3 not found. Please install Python 3.8 or higher."
        exit 1
    fi
    
    # Install pip if not available
    if ! command_exists pip3; then
        print_status "Installing pip..."
        curl https://bootstrap.pypa.io/get-pip.py | python3
    fi
    
    # Install Python packages
    if [ -f "pyproject.toml" ]; then
        print_status "Installing from pyproject.toml..."
        pip3 install .
    else
        print_status "Installing Python packages directly..."
        pip3 install discord.py psycopg2-binary python-dotenv requests beautifulsoup4 trafilatura aiohttp openai cryptography selenium webdriver-manager lxml base58
    fi
    
    print_success "Python dependencies installed"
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

# Create startup script
create_startup_script() {
    print_status "Creating startup script..."
    
    cat > start.sh << 'EOF'
#!/bin/bash

# CARTEL Bot Startup Script
# Starts both Discord bot and web server

echo "🚀 Starting CARTEL Discord Bot System"
echo "====================================="

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m'

print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "❌ .env file not found. Please create one with required environment variables."
    exit 1
fi

# Load environment variables
source .env

# Check if required variables are set
if [ -z "$DISCORD_BOT_TOKEN" ] || [ -z "$DATABASE_URL" ]; then
    echo "❌ Required environment variables not set. Check your .env file."
    exit 1
fi

# Function to cleanup background processes
cleanup() {
    echo "🛑 Shutting down services..."
    if [ ! -z "$BOT_PID" ]; then
        kill $BOT_PID 2>/dev/null
    fi
    if [ ! -z "$WEB_PID" ]; then
        kill $WEB_PID 2>/dev/null
    fi
    exit 0
}

# Trap cleanup on script exit
trap cleanup EXIT INT TERM

# Start Discord bot in background
print_status "Starting Discord bot..."
python3 bot.py &
BOT_PID=$!
print_success "Discord bot started (PID: $BOT_PID)"

# Wait a moment for bot to initialize
sleep 2

# Start web server in background
print_status "Starting web server..."
node server.js &
WEB_PID=$!
print_success "Web server started (PID: $WEB_PID)"

print_success "Both services are running!"
print_status "Discord Bot PID: $BOT_PID"
print_status "Web Server PID: $WEB_PID"
print_status "Web dashboard available at: http://localhost:5000"
print_status "Press Ctrl+C to stop all services"

# Wait for background processes
wait
EOF

    chmod +x start.sh
    print_success "Startup script created: start.sh"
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
    
    # Create startup script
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