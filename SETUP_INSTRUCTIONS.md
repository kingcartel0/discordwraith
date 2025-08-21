# CARTEL Discord Bot - Setup Instructions

## 🚀 Quick Start Guide

### Prerequisites
- Fresh Ubuntu 24.04 LTS server or desktop
- User account with sudo privileges
- Internet connection

### Step 1: Download and Run Install Script

```bash
# Download the install script
wget https://your-server.com/install_ubuntu.sh
# OR copy it from your local machine

# Make it executable
chmod +x install_ubuntu.sh

# Run the installation
./install_ubuntu.sh
```

The script will:
- Install all system dependencies
- Set up Python 3.11 and Node.js 20
- Create PostgreSQL database
- Install all required packages
- Set up project structure

### Step 2: Navigate to Project Directory

```bash
cd ~/cartel-discord-bot
```

### Step 3: Configure Environment Variables

```bash
# Copy the template
cp .env.template .env

# Edit with your credentials
nano .env
```

## 🔑 Required API Keys and Tokens

### Discord Bot Token (Required)
1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Create a new application
3. Go to "Bot" section
4. Click "Reset Token" and copy it
5. Add to `.env`: `DISCORD_TOKEN=your_token_here`

### Database (Already configured)
```env
DATABASE_URL=postgresql://cartelbot:cartelbot123@localhost:5432/cartel_discord_bot
```

### AI API Keys (Optional but recommended)

#### OpenAI (for GPT features)
1. Visit [OpenAI API Keys](https://platform.openai.com/api-keys)
2. Create new secret key
3. Add to `.env`: `OPENAI_API_KEY=your_key_here`

#### Anthropic Claude (for advanced AI)
1. Visit [Anthropic Console](https://console.anthropic.com/)
2. Generate API key
3. Add to `.env`: `ANTHROPIC_API_KEY=your_key_here`

#### Google Gemini (for AI features)
1. Go to [Google AI Studio](https://aistudio.google.com/app/apikey)
2. Create API key
3. Add to `.env`: `GOOGLE_GEMINI_API_KEY=your_key_here`

#### Groq (for fast AI inference)
1. Visit [Groq Console](https://console.groq.com/keys)
2. Create API key
3. Add to `.env`: `GROQ_API_KEY=your_key_here`

### Monitoring (Optional)

#### Sentry (Error tracking)
1. Create account at [Sentry.io](https://sentry.io/)
2. Create new project
3. Copy DSN to `.env`: `SENTRY_DSN=your_dsn_here`

#### DataDog (Performance monitoring)
1. Sign up at [DataDog](https://www.datadoghq.com/)
2. Get API key from account settings
3. Add to `.env`: `DATADOG_API_KEY=your_key_here`

### Star Citizen APIs (Optional)

#### Star Citizen API
1. Register at [Star Citizen API](https://api.starcitizen.events/)
2. Get API key
3. Add to `.env`: `STARCITIZEN_API_KEY=your_key_here`

### Weather API (Optional)
1. Sign up at [OpenWeatherMap](https://openweathermap.org/api)
2. Get free API key
3. Add to `.env`: `WEATHER_API_KEY=your_key_here`

## 📁 Copy Your Bot Files

Copy all your bot files to the project directory:

```bash
# Copy main bot files
cp /path/to/your/bot.py ~/cartel-discord-bot/
cp /path/to/your/server.js ~/cartel-discord-bot/

# Copy utils directory
cp -r /path/to/your/utils/ ~/cartel-discord-bot/

# Copy other directories
cp -r /path/to/your/{modules,api,static,views,config,data}/ ~/cartel-discord-bot/
```

## 🏃 Starting the Bot

### Method 1: Using the startup script (Recommended)
```bash
./start.sh
```

### Method 2: Manual start
```bash
# Activate virtual environment
source venv/bin/activate

# Start the bot
python3 bot.py &

# Start web dashboard
node server.js &
```

### Method 3: Using systemd services
```bash
# Enable and start services
sudo systemctl enable cartel-discord-bot
sudo systemctl start cartel-discord-bot

sudo systemctl enable cartel-web-dashboard
sudo systemctl start cartel-web-dashboard
```

## 📊 Monitoring and Management

### Check Service Status
```bash
# Check bot status
systemctl status cartel-discord-bot

# Check web dashboard
systemctl status cartel-web-dashboard

# Check database
systemctl status postgresql

# Check Redis
systemctl status redis-server
```

### View Logs
```bash
# Real-time bot logs
journalctl -u cartel-discord-bot -f

# Web dashboard logs
journalctl -u cartel-web-dashboard -f

# All logs from today
journalctl --since today
```

### Management Commands
```bash
# Update dependencies
./update.sh

# Create backup
./backup.sh

# Stop services
sudo systemctl stop cartel-discord-bot cartel-web-dashboard

# Restart services
sudo systemctl restart cartel-discord-bot cartel-web-dashboard
```

## 🌐 Accessing Services

- **Web Dashboard**: http://your-server-ip:5000
- **PostgreSQL**: localhost:5432
- **Redis**: localhost:6379

## 🔧 Configuration Files

### Main Configuration
- **Environment**: `.env`
- **Python Dependencies**: `requirements.txt`
- **Node Dependencies**: `package.json`

### Service Files
- **Bot Service**: `/etc/systemd/system/cartel-discord-bot.service`
- **Web Service**: `/etc/systemd/system/cartel-web-dashboard.service`
- **Log Rotation**: `/etc/logrotate.d/cartel-discord-bot`

## 🛠️ Troubleshooting

### Bot Won't Start
1. Check Discord token in `.env`
2. Verify virtual environment: `source venv/bin/activate`
3. Check logs: `journalctl -u cartel-discord-bot -n 50`
4. Test database connection: `psql -h localhost -U cartelbot -d cartel_discord_bot`

### Database Issues
```bash
# Reset database password
sudo -u postgres psql
ALTER USER cartelbot PASSWORD 'cartelbot123';

# Check database connection
psql -h localhost -U cartelbot -d cartel_discord_bot -c "SELECT 1;"
```

### Permission Issues
```bash
# Fix file permissions
sudo chown -R $USER:$USER ~/cartel-discord-bot
chmod +x ~/cartel-discord-bot/*.sh
```

### Missing Dependencies
```bash
# Reinstall Python packages
source venv/bin/activate
pip install -r requirements.txt --force-reinstall

# Reinstall Node packages
npm install --force
```

### Firewall Issues
```bash
# Check firewall status
sudo ufw status

# Allow required ports
sudo ufw allow 5000/tcp
sudo ufw allow ssh
```

## 📈 Performance Optimization

### For Production Servers
1. **Enable swap** (if less than 4GB RAM):
   ```bash
   sudo fallocate -l 2G /swapfile
   sudo chmod 600 /swapfile
   sudo mkswap /swapfile
   sudo swapon /swapfile
   echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
   ```

2. **Optimize PostgreSQL**:
   ```bash
   sudo nano /etc/postgresql/16/main/postgresql.conf
   # Adjust: shared_buffers, effective_cache_size, work_mem
   sudo systemctl restart postgresql
   ```

3. **Set up process monitoring**:
   ```bash
   sudo apt install htop iotop
   ```

## 🔄 Updates and Maintenance

### Regular Updates
```bash
# Weekly maintenance
./update.sh
./backup.sh

# System updates
sudo apt update && sudo apt upgrade -y

# Log cleanup
sudo journalctl --vacuum-time=30d
```

### Security Updates
```bash
# Enable automatic security updates
sudo dpkg-reconfigure -plow unattended-upgrades

# Check for security updates
sudo unattended-upgrades --dry-run
```

## 📞 Support

### Log Files Location
- **Application Logs**: `~/cartel-discord-bot/logs/`
- **System Logs**: `/var/log/`
- **Service Logs**: `journalctl -u service-name`

### Common Log Commands
```bash
# Last 100 lines of bot logs
journalctl -u cartel-discord-bot -n 100

# Follow logs in real-time
journalctl -u cartel-discord-bot -f

# Logs from last hour
journalctl -u cartel-discord-bot --since "1 hour ago"

# All errors from today
journalctl --since today --priority=err
```

## ✅ Verification Checklist

- [ ] Ubuntu 24.04 LTS installed
- [ ] Install script completed successfully
- [ ] `.env` file configured with Discord token
- [ ] Bot files copied to project directory
- [ ] Database connection working
- [ ] Bot starts without errors
- [ ] Web dashboard accessible
- [ ] Discord bot online and responding
- [ ] Services enabled for auto-start
- [ ] Backups configured

## 🎯 Next Steps

1. **Configure Discord permissions** for your bot
2. **Set up slash commands** in your Discord server
3. **Configure monitoring** (Sentry, DataDog)
4. **Set up SSL certificate** for web dashboard (if public)
5. **Configure domain name** (if needed)
6. **Set up automated backups** to external storage
7. **Configure alerting** for service failures

Your CARTEL Discord Bot should now be fully operational! 🚀