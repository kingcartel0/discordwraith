# Star Citizen Discord Bot - VPS Installation Guide

This guide provides step-by-step instructions for deploying the Star Citizen Discord Bot on a Virtual Private Server (VPS).

## Table of Contents
1. [System Requirements](#system-requirements)
2. [Server Setup](#server-setup)
3. [Dependency Installation](#dependency-installation)
4. [Database Setup](#database-setup)
5. [Discord Application Setup](#discord-application-setup)
6. [Environment Configuration](#environment-configuration)
7. [Bot Deployment](#bot-deployment)
8. [Service Management](#service-management)
9. [Troubleshooting](#troubleshooting)

## System Requirements

### Minimum Specifications
- **OS**: Ubuntu 20.04+ / Debian 11+ / CentOS 8+
- **CPU**: 1 vCPU (2 vCPU recommended)
- **RAM**: 1GB (2GB recommended)
- **Storage**: 10GB available space
- **Network**: Stable internet connection

### Required Software
- Python 3.11+
- Node.js 18+
- PostgreSQL 13+
- Git
- PM2 (for process management)

## Server Setup

### 1. Initial Server Configuration

```bash
# Update system packages
sudo apt update && sudo apt upgrade -y

# Install essential tools
sudo apt install -y curl wget git unzip software-properties-common

# Create application user
sudo useradd -m -s /bin/bash scbot
sudo usermod -aG sudo scbot

# Switch to application user
sudo su - scbot
```

### 2. Security Configuration

```bash
# Configure firewall (adjust ports as needed)
sudo ufw enable
sudo ufw allow ssh
sudo ufw allow 5000/tcp  # Web dashboard port
sudo ufw allow 5432/tcp  # PostgreSQL port (if external access needed)
```

## Dependency Installation

### 1. Install Python 3.11+

```bash
# Add Python repository
sudo add-apt-repository ppa:deadsnakes/ppa
sudo apt update

# Install Python 3.11
sudo apt install -y python3.11 python3.11-dev python3.11-venv python3-pip

# Create symlink for python3
sudo update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.11 1
```

### 2. Install Node.js 18+

```bash
# Install Node.js via NodeSource repository
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt install -y nodejs

# Verify installation
node --version  # Should be v18.x.x or higher
npm --version
```

### 3. Install PostgreSQL

```bash
# Install PostgreSQL
sudo apt install -y postgresql postgresql-contrib

# Start and enable PostgreSQL
sudo systemctl start postgresql
sudo systemctl enable postgresql

# Configure PostgreSQL user
sudo -u postgres createuser --interactive scbot
sudo -u postgres createdb scbot_db --owner=scbot
```

### 4. Install Process Manager

```bash
# Install PM2 globally
sudo npm install -g pm2

# Setup PM2 startup script
pm2 startup
# Follow the instructions provided by the command above
```

## Database Setup

### 1. PostgreSQL Configuration

```bash
# Connect to PostgreSQL as postgres user
sudo -u postgres psql

# Create database and user
CREATE USER scbot_user WITH PASSWORD 'your_secure_password_here';
CREATE DATABASE scbot_production OWNER scbot_user;
GRANT ALL PRIVILEGES ON DATABASE scbot_production TO scbot_user;

# Enable required extensions
\c scbot_production
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

# Exit PostgreSQL
\q
```

### 2. Database Security

```bash
# Configure PostgreSQL authentication
sudo nano /etc/postgresql/*/main/pg_hba.conf

# Add this line for local connections:
# local   scbot_production    scbot_user                     md5

# Restart PostgreSQL
sudo systemctl restart postgresql
```

## Discord Application Setup

### 1. Create Discord Application

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Click "New Application" and name it (e.g., "Star Citizen Bot")
3. Navigate to "Bot" section and click "Add Bot"
4. Save the **Bot Token** for later use

### 2. Configure Bot Permissions

Required bot permissions:
- Send Messages
- Use Slash Commands
- Manage Roles
- Read Message History
- Embed Links
- Attach Files
- Use External Emojis

### 3. OAuth2 Setup

1. Go to "OAuth2" → "General"
2. Add redirect URI: `https://yourdomain.com/auth/discord/callback`
3. Save **Client ID** and **Client Secret**

### 4. Enable Privileged Intents

In Bot settings, enable:
- Presence Intent
- Server Members Intent
- Message Content Intent

## Environment Configuration

### 1. Clone Repository

```bash
# Navigate to home directory
cd /home/scbot

# Clone the repository
git clone https://github.com/yourusername/star-citizen-bot.git
cd star-citizen-bot

# Set proper permissions
sudo chown -R scbot:scbot /home/scbot/star-citizen-bot
```

### 2. Create Environment File

```bash
# Copy environment template
cp .env.example .env

# Edit environment variables
nano .env
```

### 3. Environment Variables Configuration

Add the following to your `.env` file:

```env
# Discord Configuration
DISCORD_BOT_TOKEN=your_discord_bot_token_here
DISCORD_CLIENT_ID=your_discord_client_id_here
DISCORD_CLIENT_SECRET=your_discord_client_secret_here

# Database Configuration
DATABASE_URL=postgresql://scbot_user:your_secure_password_here@localhost:5432/scbot_production

# Web Dashboard Configuration
SESSION_SECRET=generate_a_random_32_character_string_here
PORT=5000

# Bot Configuration
SC_ORGANIZATION=CARTEL
VERIFIED_ROLE_NAME=Star Citizen

# Optional: Star Citizen API (for enhanced status monitoring)
STARCITIZEN_API_KEY=your_api_key_here

# Production Settings
NODE_ENV=production
REPLIT_DOMAINS=yourdomain.com
```

### 4. Generate Session Secret

```bash
# Generate a secure session secret
node -e "console.log(require('crypto').randomBytes(32).toString('hex'))"
# Copy the output to SESSION_SECRET in .env
```

## Bot Deployment

### 1. Install Python Dependencies

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Python packages
pip install --upgrade pip
pip install -r deployment-requirements.txt
```

### 2. Install Node.js Dependencies

```bash
# Install Node.js packages
npm install --production
```

### 3. Database Initialization

```bash
# Test database connection
python3 -c "
import psycopg2
import os
from dotenv import load_dotenv
load_dotenv()
conn = psycopg2.connect(os.getenv('DATABASE_URL'))
print('Database connection successful!')
conn.close()
"
```

### 4. Configure Systemd Services

Create bot service file:

```bash
sudo nano /etc/systemd/system/scbot-discord.service
```

Add the following content:

```ini
[Unit]
Description=Star Citizen Discord Bot
After=network.target postgresql.service

[Service]
Type=simple
User=scbot
WorkingDirectory=/home/scbot/star-citizen-bot
Environment=PATH=/home/scbot/star-citizen-bot/venv/bin
ExecStart=/home/scbot/star-citizen-bot/venv/bin/python bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Create web service file:

```bash
sudo nano /etc/systemd/system/scbot-web.service
```

Add the following content:

```ini
[Unit]
Description=Star Citizen Bot Web Dashboard
After=network.target postgresql.service

[Service]
Type=simple
User=scbot
WorkingDirectory=/home/scbot/star-citizen-bot
ExecStart=/usr/bin/node server.js
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### 5. Enable and Start Services

```bash
# Reload systemd
sudo systemctl daemon-reload

# Enable services
sudo systemctl enable scbot-discord.service
sudo systemctl enable scbot-web.service

# Start services
sudo systemctl start scbot-discord.service
sudo systemctl start scbot-web.service

# Check service status
sudo systemctl status scbot-discord.service
sudo systemctl status scbot-web.service
```

## Service Management

### Common Commands

```bash
# Check bot logs
sudo journalctl -u scbot-discord.service -f

# Check web dashboard logs
sudo journalctl -u scbot-web.service -f

# Restart services
sudo systemctl restart scbot-discord.service
sudo systemctl restart scbot-web.service

# Stop services
sudo systemctl stop scbot-discord.service
sudo systemctl stop scbot-web.service
```

### Using PM2 (Alternative)

```bash
# Create PM2 ecosystem file
nano ecosystem.config.js
```

Add the following content:

```javascript
module.exports = {
  apps: [
    {
      name: 'scbot-discord',
      script: 'bot.py',
      interpreter: '/home/scbot/star-citizen-bot/venv/bin/python',
      cwd: '/home/scbot/star-citizen-bot',
      env: {
        NODE_ENV: 'production'
      },
      error_file: './logs/discord-error.log',
      out_file: './logs/discord-out.log',
      log_file: './logs/discord-combined.log',
      time: true
    },
    {
      name: 'scbot-web',
      script: 'server.js',
      cwd: '/home/scbot/star-citizen-bot',
      env: {
        NODE_ENV: 'production',
        PORT: 5000
      },
      error_file: './logs/web-error.log',
      out_file: './logs/web-out.log',
      log_file: './logs/web-combined.log',
      time: true
    }
  ]
};
```

```bash
# Create logs directory
mkdir -p logs

# Start applications with PM2
pm2 start ecosystem.config.js

# Save PM2 configuration
pm2 save
```

## Reverse Proxy Setup (Nginx)

### 1. Install Nginx

```bash
sudo apt install -y nginx
```

### 2. Configure Nginx

```bash
sudo nano /etc/nginx/sites-available/scbot
```

Add the following configuration:

```nginx
server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;
    
    location / {
        proxy_pass http://localhost:5000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
    }
}
```

```bash
# Enable site
sudo ln -s /etc/nginx/sites-available/scbot /etc/nginx/sites-enabled/

# Test configuration
sudo nginx -t

# Restart Nginx
sudo systemctl restart nginx
```

### 3. SSL Certificate (Let's Encrypt)

```bash
# Install Certbot
sudo apt install -y certbot python3-certbot-nginx

# Obtain SSL certificate
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com

# Test auto-renewal
sudo certbot renew --dry-run
```

## Monitoring and Maintenance

### 1. Log Rotation

```bash
sudo nano /etc/logrotate.d/scbot
```

Add the following content:

```
/home/scbot/star-citizen-bot/logs/*.log {
    daily
    missingok
    rotate 14
    compress
    notifempty
    create 644 scbot scbot
    postrotate
        pm2 reload all
    endscript
}
```

### 2. Backup Script

```bash
nano /home/scbot/backup.sh
```

Add the following content:

```bash
#!/bin/bash
BACKUP_DIR="/home/scbot/backups"
DATE=$(date +%Y%m%d_%H%M%S)

# Create backup directory
mkdir -p $BACKUP_DIR

# Backup database
pg_dump -U scbot_user -h localhost scbot_production > "$BACKUP_DIR/db_backup_$DATE.sql"

# Backup configuration
cp /home/scbot/star-citizen-bot/.env "$BACKUP_DIR/env_backup_$DATE"

# Keep only last 7 days of backups
find $BACKUP_DIR -name "*.sql" -mtime +7 -delete
find $BACKUP_DIR -name "env_backup_*" -mtime +7 -delete

echo "Backup completed: $DATE"
```

```bash
# Make script executable
chmod +x /home/scbot/backup.sh

# Add to crontab for daily backups
crontab -e
# Add this line:
# 0 2 * * * /home/scbot/backup.sh
```

## Troubleshooting

### Common Issues

#### Bot Not Starting
```bash
# Check bot logs
sudo journalctl -u scbot-discord.service -n 50

# Common causes:
# - Invalid Discord token
# - Database connection issues
# - Missing Python dependencies
```

#### Web Dashboard Not Accessible
```bash
# Check web service logs
sudo journalctl -u scbot-web.service -n 50

# Check if port is listening
sudo netstat -tulpn | grep :5000

# Common causes:
# - Port already in use
# - Missing Node.js dependencies
# - Invalid session secret
```

#### Database Connection Issues
```bash
# Test PostgreSQL connection
sudo -u postgres psql -c "SELECT version();"

# Check PostgreSQL status
sudo systemctl status postgresql

# Test bot database connection
python3 -c "
import psycopg2
import os
from dotenv import load_dotenv
load_dotenv()
try:
    conn = psycopg2.connect(os.getenv('DATABASE_URL'))
    print('Database connection successful!')
    conn.close()
except Exception as e:
    print(f'Database connection failed: {e}')
"
```

### Performance Monitoring

```bash
# Monitor system resources
htop

# Monitor disk usage
df -h

# Monitor PostgreSQL performance
sudo -u postgres psql -c "
SELECT pid, now() - pg_stat_activity.query_start AS duration, query 
FROM pg_stat_activity 
WHERE (now() - pg_stat_activity.query_start) > interval '5 minutes';
"
```

### Updates and Maintenance

```bash
# Update bot code
cd /home/scbot/star-citizen-bot
git pull origin main

# Update Python dependencies
source venv/bin/activate
pip install -r requirements.txt --upgrade

# Update Node.js dependencies
npm update

# Restart services
sudo systemctl restart scbot-discord.service
sudo systemctl restart scbot-web.service
```

## Security Considerations

1. **Firewall Configuration**: Only open necessary ports
2. **Regular Updates**: Keep system and dependencies updated
3. **Strong Passwords**: Use secure passwords for database and secrets
4. **SSL/TLS**: Always use HTTPS for web dashboard
5. **Backup Strategy**: Regular automated backups
6. **Monitoring**: Set up log monitoring and alerts
7. **Access Control**: Limit SSH access and use key-based authentication

## Support

For additional support:
- Check project documentation in `replit.md`
- Review troubleshooting guides in the repository
- Monitor application logs for error details
- Ensure all environment variables are correctly configured

---

**Note**: Replace all placeholder values (passwords, tokens, domains) with your actual configuration. Never commit sensitive information to version control.