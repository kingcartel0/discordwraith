# CARTEL Discord Bot

A comprehensive Discord bot for Star Citizen organizations, featuring advanced verification systems, licensing management, status monitoring, and web dashboard functionality.

## Features

- **Star Citizen Verification**: Verify organization membership via RSI website scraping
- **Discord Monetization**: Native Discord payment integration for premium licensing
- **Status Monitoring**: Real-time Star Citizen service status tracking
- **Web Dashboard**: OAuth-authenticated web interface for server configuration
- **Guild Management**: Per-server settings with persistent storage
- **License System**: Cryptographically secure license generation and management

## Quick Start

### Automated Installation

**For Linux/macOS/Replit:**
```bash
./install.sh
```

**For Windows:**
```batch
install.bat
```

### Manual Installation

1. **Install Dependencies**
   - Python 3.8+ with pip
   - Node.js 18+ with npm
   - PostgreSQL database

2. **Install Python packages:**
   ```bash
   pip install discord.py psycopg2-binary python-dotenv requests beautifulsoup4 trafilatura aiohttp
   ```

3. **Install Node.js packages:**
   ```bash
   npm install express ejs passport passport-discord express-session connect-sqlite3 helmet compression
   ```

4. **Configure Environment**
   - Copy `.env.example` to `.env`
   - Set required environment variables (see Configuration section)

5. **Start Services**
   ```bash
   # Linux/macOS
   ./start.sh
   
   # Windows
   start.bat
   
   # Manual
   python bot.py &
   node server.js
   ```

## Configuration

### Required Environment Variables

Create a `.env` file with the following variables:

```env
# Discord Bot Configuration
DISCORD_BOT_TOKEN=your_bot_token_here
DISCORD_CLIENT_ID=your_client_id_here
DISCORD_CLIENT_SECRET=your_client_secret_here

# Database Configuration
DATABASE_URL=postgresql://username:password@host:port/database

# Web Dashboard
SESSION_SECRET=your_random_session_secret_here

# Optional Configuration
SC_ORGANIZATION=your_default_org_name
VERIFIED_ROLE_NAME=your_default_role_name
STARCITIZEN_API_KEY=optional_api_key
```

### Discord Bot Setup

1. **Create Discord Application**
   - Visit [Discord Developer Portal](https://discord.com/developers/applications)
   - Create new application
   - Navigate to "Bot" section
   - Create bot and copy token to `DISCORD_BOT_TOKEN`

2. **Configure OAuth2**
   - In "OAuth2" section, copy Client ID to `DISCORD_CLIENT_ID`
   - Copy Client Secret to `DISCORD_CLIENT_SECRET`
   - Add redirect URL: `http://localhost:5000/auth/discord/callback`

3. **Enable Monetization**
   - In "Monetization" section, enable monetization
   - Create SKU for license sales
   - Update SKU ID in `utils/monetization.py`

4. **Bot Permissions**
   - Enable required intents: Server Members, Message Content
   - Add bot to server with Administrator permissions

### Database Setup

**PostgreSQL (Recommended):**
```sql
CREATE DATABASE cartel_bot;
CREATE USER cartel_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE cartel_bot TO cartel_user;
```

**Replit (Automatic):**
- PostgreSQL service is configured automatically
- Database URL provided in environment

## Project Structure

```
├── bot.py                 # Main Discord bot file
├── server.js             # Web dashboard server
├── config.py             # Configuration management
├── utils/                # Core utilities
│   ├── database.py       # Database operations
│   ├── monetization.py   # Discord monetization system
│   ├── licensing.py      # License management
│   ├── guild_config.py   # Server configuration
│   ├── sc_verifier.py    # Star Citizen verification
│   └── status_monitor.py # Status monitoring
├── views/                # Web dashboard templates
├── public/               # Static web assets
├── install.sh            # Linux/macOS installer
├── install.bat           # Windows installer
├── start.sh              # Linux/macOS startup script
└── .env.example          # Environment template
```

## Usage

### Discord Commands

**Verification:**
- `/verify` - Start organization verification process
- `/unverify` - Remove verification status
- `/profile <handle>` - View Star Citizen profile

**Administration:**
- `/setup` - Quick server setup wizard
- `/setorg <organization>` - Set target organization
- `/setrole <role>` - Set verified role
- `/setlogchannel` - Set logging channel

**Status Monitoring:**
- `/scstatus` - Check Star Citizen services
- `/status` - Bot status information

**Licensing (Bot Managers):**
- `/generate_license` - Create new license
- `/list_licenses` - View all licenses
- `/revoke_license` - Revoke license

### Web Dashboard

Access the web dashboard at `http://localhost:5000` (or your deployed URL).

**Features:**
- Discord OAuth2 authentication
- Server configuration management
- Real-time bot status
- License management interface

## Deployment

### Replit Deployment

1. Import project to Replit
2. Configure environment variables in Secrets
3. Services start automatically

### VPS Deployment

1. Clone repository to server
2. Run installation script: `./install.sh`
3. Configure environment variables
4. Set up systemd services (see `INSTALLATION_GUIDE.md`)
5. Configure reverse proxy (Nginx recommended)

### Docker Deployment

```dockerfile
# Example Dockerfile configuration
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 5000

CMD ["./start.sh"]
```

## Development

### Adding Features

1. **Discord Commands:** Add to `bot.py`
2. **Web Routes:** Add to `server.js`
3. **Database Operations:** Extend utilities in `utils/`
4. **Web Templates:** Create in `views/`

### Testing

```bash
# Test purchase notifications
python test_dm_purchase_flow.py

# Test status monitoring
python test_status_monitoring.py

# Test guild API
python test_guild_api.py
```

## Troubleshooting

### Common Issues

**Bot not responding:**
- Check bot token is correct
- Verify bot has required permissions
- Check bot is online in Discord

**Database errors:**
- Verify DATABASE_URL is correct
- Check PostgreSQL service is running
- Ensure database exists and is accessible

**DM delivery issues:**
- DMs may go to Message Requests folder
- Users need to allow DMs from server members
- Check Discord privacy settings

**Web dashboard not accessible:**
- Verify port 5000 is not blocked
- Check OAuth2 redirect URLs are configured
- Ensure SESSION_SECRET is set

### Debug Commands

```bash
# Check bot status
/botstatus

# Debug lifecycle events
/debug_lifecycle

# Test purchase notifications
/test_purchase_notification

# View monetization stats
/monetization_stats
```

## Contributing

1. Fork the repository
2. Create feature branch
3. Make changes with tests
4. Submit pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support and questions:
- Check troubleshooting section above
- Review installation guides
- Create GitHub issue for bugs
- Contact project maintainers

## Changelog

See `replit.md` for detailed changelog and project updates.