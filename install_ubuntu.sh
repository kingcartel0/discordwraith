#!/bin/bash

# CARTEL Discord Bot - Ubuntu 24.04 LTS Easy Install Script
# This script sets up all dependencies and requirements for the Discord bot project

set -e  # Exit on any error

echo "🚀 CARTEL Discord Bot - Ubuntu 24.04 LTS Installation Script"
echo "============================================================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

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

# Check if running as root
if [[ $EUID -eq 0 ]]; then
   print_error "This script should not be run as root for security reasons"
   print_status "Please run as a regular user with sudo privileges"
   exit 1
fi

# Check Ubuntu version
print_status "Checking Ubuntu version..."
if ! lsb_release -d | grep -q "Ubuntu 24.04"; then
    print_warning "This script is designed for Ubuntu 24.04 LTS"
    print_warning "Your system: $(lsb_release -d)"
    read -p "Continue anyway? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Update system packages
print_status "Updating system packages..."
sudo apt update
sudo apt upgrade -y
print_success "System packages updated"

# Install essential system dependencies
print_status "Installing essential system dependencies..."
sudo apt install -y \
    curl \
    wget \
    git \
    build-essential \
    software-properties-common \
    apt-transport-https \
    ca-certificates \
    gnupg \
    lsb-release \
    unzip \
    vim \
    htop \
    screen \
    tmux \
    jq \
    tree
print_success "Essential dependencies installed"

# Install Python 3.11 and pip
print_status "Installing Python 3.11 and development tools..."
sudo apt install -y \
    python3.11 \
    python3.11-dev \
    python3.11-venv \
    python3-pip \
    python3-setuptools \
    python3-wheel \
    libpq-dev \
    libffi-dev \
    libssl-dev \
    libjpeg-dev \
    libpng-dev \
    libfreetype6-dev \
    libxml2-dev \
    libxslt1-dev \
    zlib1g-dev

# Set Python 3.11 as default python3
sudo update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.11 1
print_success "Python 3.11 installed and configured"

# Install Node.js 20 LTS
print_status "Installing Node.js 20 LTS..."
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs
print_success "Node.js $(node --version) installed"

# Install PostgreSQL
print_status "Installing PostgreSQL..."
sudo apt install -y postgresql postgresql-contrib postgresql-client
sudo systemctl start postgresql
sudo systemctl enable postgresql
print_success "PostgreSQL installed and started"

# Install Redis (useful for caching)
print_status "Installing Redis..."
sudo apt install -y redis-server
sudo systemctl start redis-server
sudo systemctl enable redis-server
print_success "Redis installed and started"

# Install Chrome/Chromium for Selenium (if needed)
print_status "Installing Google Chrome for Selenium..."
wget -q -O - https://dl.google.com/linux/linux_signing_key.pub | sudo apt-key add -
echo "deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main" | sudo tee /etc/apt/sources.list.d/google-chrome.list
sudo apt update
sudo apt install -y google-chrome-stable
print_success "Google Chrome installed"

# Install additional media libraries
print_status "Installing media processing libraries..."
sudo apt install -y \
    ffmpeg \
    imagemagick \
    libmagickwand-dev \
    webp \
    gifsicle
print_success "Media libraries installed"

# Create project directory
PROJECT_DIR="$HOME/cartel-discord-bot"
print_status "Setting up project directory at $PROJECT_DIR..."

if [ -d "$PROJECT_DIR" ]; then
    print_warning "Project directory already exists"
    read -p "Remove existing directory and start fresh? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        rm -rf "$PROJECT_DIR"
    else
        PROJECT_DIR="$HOME/cartel-discord-bot-$(date +%Y%m%d-%H%M%S)"
        print_status "Using new directory: $PROJECT_DIR"
    fi
fi

mkdir -p "$PROJECT_DIR"
cd "$PROJECT_DIR"

# Clone or copy project files
print_status "Setting up project structure..."
# Create basic directory structure
mkdir -p {utils,modules,api,static,views,config,data,logs,scripts}

# Create Python virtual environment
print_status "Creating Python virtual environment..."
python3 -m venv venv
source venv/bin/activate
print_success "Python virtual environment created"

# Upgrade pip
print_status "Upgrading pip..."
pip install --upgrade pip setuptools wheel
print_success "Pip upgraded"

# Create requirements.txt from pyproject.toml dependencies
print_status "Creating requirements.txt..."
cat > requirements.txt << 'EOF'
aiofiles>=24.1.0
aiohttp>=3.12.12
anthropic>=0.58.2
asyncpg>=0.30.0
base58>=2.1.1
beautifulsoup4>=4.13.4
cryptography>=45.0.4
datadog>=0.52.1
discord.py>=2.5.2
flask>=3.1.1
flask-login>=0.6.3
flask-session>=0.8.0
flask-wtf>=1.2.2
flightradar24>=0.3.1
flightradarapi>=1.4.0
google-genai>=1.29.0
google-generativeai>=0.8.5
groq>=0.31.0
lxml>=5.4.0
numpy>=2.3.1
openai>=1.86.0
pillow>=11.3.0
pilmoji>=2.0.4
psutil>=7.0.0
psycopg2-binary>=2.9.10
python-dotenv>=1.1.0
pytz>=2025.2
requests>=2.32.4
selenium>=4.33.0
sentry-sdk>=2.33.2
sift-stack-py>=0.7.0
together>=1.5.23
traffic>=2.13
trafilatura>=2.0.0
webdriver-manager>=4.0.2
EOF

# Install Python dependencies
print_status "Installing Python dependencies..."
pip install -r requirements.txt
print_success "Python dependencies installed"

# Create package.json
print_status "Creating Node.js package.json..."
cat > package.json << 'EOF'
{
  "name": "cartel-discord-bot",
  "version": "1.0.0",
  "description": "CARTEL Discord Bot Project",
  "main": "server.js",
  "scripts": {
    "start": "node server.js",
    "dev": "node server.js",
    "bot": "python3 bot.py"
  },
  "dependencies": {
    "express": "^4.18.2",
    "dotenv": "^16.0.3"
  }
}
EOF

# Install Node.js dependencies
print_status "Installing Node.js dependencies..."
npm install
print_success "Node.js dependencies installed"

# Setup PostgreSQL database
print_status "Setting up PostgreSQL database..."
sudo -u postgres psql << 'EOF'
CREATE USER cartelbot WITH PASSWORD 'cartelbot123';
CREATE DATABASE cartel_discord_bot OWNER cartelbot;
GRANT ALL PRIVILEGES ON DATABASE cartel_discord_bot TO cartelbot;
\q
EOF
print_success "PostgreSQL database created"

# Create environment file template
print_status "Creating environment configuration template..."
cat > .env.template << 'EOF'
# Discord Bot Configuration
DISCORD_TOKEN=your_discord_bot_token_here
DISCORD_BOT_TOKEN=your_discord_bot_token_here
MAIN_BOT_TOKEN=your_discord_bot_token_here
LOOTBOX_BOT_TOKEN=your_lootbox_bot_token_here

# Database Configuration
DATABASE_URL=postgresql://cartelbot:cartelbot123@localhost:5432/cartel_discord_bot

# API Keys
OPENAI_API_KEY=your_openai_api_key_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here
GOOGLE_GEMINI_API_KEY=your_gemini_api_key_here
GROQ_API_KEY=your_groq_api_key_here
TOGETHER_API_KEY=your_together_api_key_here

# Monitoring
SENTRY_DSN=your_sentry_dsn_here
DATADOG_API_KEY=your_datadog_api_key_here

# Star Citizen APIs
STARCITIZEN_API_KEY=your_starcitizen_api_key_here
STAR_CITIZEN_WIKI_TOKEN=your_wiki_token_here

# Other APIs
WEATHER_API_KEY=your_openweathermap_api_key_here
COINGECKO_API_KEY=your_coingecko_api_key_here

# Server Configuration
PORT=5000
NODE_ENV=production
EOF

# Create systemd service files
print_status "Creating systemd service files..."
sudo tee /etc/systemd/system/cartel-discord-bot.service > /dev/null << EOF
[Unit]
Description=CARTEL Discord Bot
After=network.target postgresql.service redis.service
Wants=postgresql.service redis.service

[Service]
Type=simple
User=$USER
WorkingDirectory=$PROJECT_DIR
Environment=PATH=$PROJECT_DIR/venv/bin
ExecStart=$PROJECT_DIR/venv/bin/python bot.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

sudo tee /etc/systemd/system/cartel-web-dashboard.service > /dev/null << EOF
[Unit]
Description=CARTEL Web Dashboard
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$PROJECT_DIR
ExecStart=/usr/bin/node server.js
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

# Reload systemd
sudo systemctl daemon-reload
print_success "Systemd services created"

# Create startup script
print_status "Creating startup script..."
cat > start.sh << 'EOF'
#!/bin/bash

# CARTEL Discord Bot Startup Script

echo "🚀 Starting CARTEL Discord Bot Services..."

# Activate Python virtual environment
source venv/bin/activate

# Check if .env file exists
if [ ! -f .env ]; then
    echo "❌ Error: .env file not found!"
    echo "Please copy .env.template to .env and configure your tokens/keys"
    exit 1
fi

# Start services
echo "🔄 Starting Discord Bot..."
python3 bot.py &
BOT_PID=$!

echo "🌐 Starting Web Dashboard..."
node server.js &
WEB_PID=$!

echo "✅ Services started!"
echo "Bot PID: $BOT_PID"
echo "Web PID: $WEB_PID"
echo ""
echo "To stop services:"
echo "kill $BOT_PID $WEB_PID"

# Wait for processes
wait
EOF

chmod +x start.sh

# Create log rotation
print_status "Setting up log rotation..."
sudo tee /etc/logrotate.d/cartel-discord-bot > /dev/null << EOF
$PROJECT_DIR/logs/*.log {
    daily
    rotate 30
    compress
    delaycompress
    missingok
    notifempty
    create 644 $USER $USER
    postrotate
        systemctl reload cartel-discord-bot cartel-web-dashboard
    endscript
}
EOF

# Create logs directory
mkdir -p logs

# Set up firewall
print_status "Configuring firewall..."
sudo ufw --force enable
sudo ufw allow ssh
sudo ufw allow 5000/tcp  # Web dashboard
sudo ufw allow 5432/tcp  # PostgreSQL (if needed externally)
print_success "Firewall configured"

# Final setup
print_status "Finalizing installation..."

# Create update script
cat > update.sh << 'EOF'
#!/bin/bash
echo "🔄 Updating CARTEL Discord Bot..."
source venv/bin/activate
pip install -r requirements.txt --upgrade
npm update
echo "✅ Update complete!"
EOF

chmod +x update.sh

# Create backup script
cat > backup.sh << 'EOF'
#!/bin/bash
BACKUP_DIR="$HOME/cartel-backups/$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP_DIR"
echo "📦 Creating backup in $BACKUP_DIR..."

# Backup database
pg_dump -h localhost -U cartelbot cartel_discord_bot > "$BACKUP_DIR/database.sql"

# Backup configuration and logs
cp -r config data logs .env "$BACKUP_DIR/" 2>/dev/null || true

echo "✅ Backup created: $BACKUP_DIR"
EOF

chmod +x backup.sh

print_success "Installation completed successfully!"

echo ""
echo "🎉 CARTEL Discord Bot Installation Complete!"
echo "=========================================="
echo ""
echo "📍 Project Location: $PROJECT_DIR"
echo ""
echo "📋 Next Steps:"
echo "1. Copy .env.template to .env:     cp .env.template .env"
echo "2. Edit .env with your tokens:     nano .env"
echo "3. Copy your bot files to:         $PROJECT_DIR"
echo "4. Start the bot:                  ./start.sh"
echo ""
echo "🔧 Management Commands:"
echo "• Start bot:           ./start.sh"
echo "• Update dependencies: ./update.sh"
echo "• Create backup:       ./backup.sh"
echo "• View logs:           journalctl -u cartel-discord-bot -f"
echo ""
echo "🔗 Services:"
echo "• PostgreSQL:          systemctl status postgresql"
echo "• Redis:               systemctl status redis-server"
echo "• Bot Service:         systemctl status cartel-discord-bot"
echo "• Web Dashboard:       systemctl status cartel-web-dashboard"
echo ""
echo "🌐 Web Dashboard will be available at: http://localhost:5000"
echo ""
echo "⚠️  Important: Configure your .env file before starting!"
echo ""

# Deactivate virtual environment
deactivate

print_success "Ready to configure and launch! 🚀"