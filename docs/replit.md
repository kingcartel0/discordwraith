# Star Citizen Discord Bot (CARTEL/Whitelist)

## Overview

This is a comprehensive Discord bot designed for Star Citizen organizations, featuring advanced verification systems, licensing management, status monitoring, and web dashboard functionality. The application uses a hybrid architecture combining Python-based Discord bot services with Node.js web server components.

## User Preferences

Preferred communication style: Simple, everyday language.

## Recent Changes

**August 13, 2025:**
- ✅ **CRITICAL DISCORD TIMEOUT FIX**: Fixed "Unknown interaction" errors in lootbox slash commands
- ✅ **IMMEDIATE DEFER PATTERN**: All lootbox commands now use interaction.response.defer() at start to prevent 3-second timeout
- ✅ **FOLLOWUP RESPONSE SYSTEM**: Switched all responses to interaction.followup.send() for proper async handling
- ✅ Resolved "0 different prizes" lootbox system issue by populating prize database
- ✅ Added 20-22 prizes to all three lootbox tiers: Initiates Case, Noble/Patron Case, Staff Team Case
- ✅ Fixed Isolated Lootbox Bot initialization error - added missing LootboxSystem attribute
- ✅ All 10 workflows operational: Bot authentication, city monitoring, price tracking, server rotations
- ✅ Lootbox system fully functional with comprehensive prize pools and proper database connections

**August 12, 2025:**
- ✅ Fixed Star Citizen verification display title extraction - resolved "Profile" fallback issue
- ✅ Improved RSI profile parsing patterns to be more specific and avoid false matches
- ✅ Added "profile" to filtered words list to prevent UI elements from being extracted as titles
- ✅ Enhanced title extraction validation with better debugging and pattern prioritization
- ✅ Fixed database cursor "already closed" errors preventing role assignment during verification
- ✅ Added comprehensive debug logging to trace badge field extraction from API vs HTML scraping
- ✅ Updated verification role assignment to use fresh database connections

**August 7, 2025:**
- ✅ Successfully deployed SCBot verification panel to constellation check channel (ID: 1383191739010908270)
- ✅ All Discord bot workflows operational with 9 slash commands synced
- ✅ Lootbox system fully functional: /lootbox open, view_available, prize_management, history, gallery, cards, delivery
- ✅ Animation theme system operational: /add-animation-theme, /view-animation-theme
- ✅ Star Citizen verification features working: /verify, /setorg, /setrole, /force-nickname, /send_verification
- ✅ Bot connected to 23 guilds with DND status and custom activity "discord.gg/cartel"
- ✅ All supporting workflows running: City Monitor, Price Refresh, Server Name/Description Rotators, Military Aircraft Tracker, Star Citizen Updates Tracker

## System Architecture

### Hybrid Multi-Service Architecture
- **Discord Bot Service**: Python-based using discord.py for real-time Discord interactions
- **Web Dashboard Service**: Node.js/Express application for configuration management  
- **Database Layer**: PostgreSQL primary with SQLite fallback support
- **Authentication System**: Discord OAuth2 for web dashboard access
- **Deployment Strategy**: Multi-process architecture with independent bot and web services

### Core Technology Stack
- **Backend**: Python 3.11+ (Discord bot), Node.js 20+ (web server)
- **Database**: PostgreSQL (production), SQLite (development/fallback)
- **Web Framework**: Express.js with EJS templating and Passport.js authentication
- **Discord Integration**: discord.py with slash commands, persistent views, and native monetization
- **External APIs**: Star Citizen RSI website integration, Discord OAuth2

## Key Components

### 1. Discord Bot Core (`bot.py`)
**Purpose**: Main Discord interaction handler with comprehensive feature set
**Key Features**:
- Star Citizen RSI profile verification system
- Premium licensing with Discord native monetization integration
- Real-time Star Citizen service status monitoring
- Guild-specific configuration management
- Slash command system with persistent views and modals

**Architecture Decision**: Python chosen for robust Discord.py ecosystem and extensive async capabilities for handling multiple Discord events simultaneously.

### 2. Web Dashboard (`server.js`)
**Purpose**: Administrative interface for bot configuration and management
**Key Features**:
- Discord OAuth2 authentication with guild permission checking
- Real-time bot status monitoring and process management
- Guild configuration interface for verification settings
- Responsive web UI with security headers and session management

**Architecture Decision**: Node.js/Express selected for rapid web development and seamless Discord OAuth integration.

### 3. Verification Engine (`utils/sc_verifier.py`)
**Purpose**: Star Citizen organization membership validation
**Implementation**:
- RSI website scraping for organization membership verification
- Handle validation and profile lookup
- Verification code system for identity confirmation
- Caching layer for performance optimization

**Architecture Decision**: Web scraping approach chosen due to lack of official RSI API, with robust error handling and rate limiting.

### 4. Database Architecture
**Design**: Multi-database approach with centralized PostgreSQL and distributed SQLite
**Tables**:
- `guild_config`: Server-specific settings (organization, roles, channels)
- `verified_users`: User verification records and status
- `licenses`: License generation, activation, and management
- `persistent_views`: Cross-restart message and view state persistence

**Architecture Decision**: PostgreSQL for production scalability with SQLite fallback for development and specific feature isolation.

## Data Flow

### 1. User Verification Flow
1. User initiates verification via slash command
2. Bot generates unique verification code
3. User adds code to RSI profile biography
4. Bot scrapes RSI organization member list
5. Verification status stored in database
6. Discord role assigned based on guild configuration

### 2. Premium Licensing Flow
1. User purchases license through Discord's native store
2. Discord triggers entitlement creation event
3. Bot generates unique CARTEL license code
4. License delivered via DM with activation instructions
5. User activates license on target server via modal interface

### 3. Web Dashboard Flow
1. User authenticates via Discord OAuth2
2. Bot permission validation for guild management access
3. Real-time data fetched from bot database
4. Configuration changes stored in PostgreSQL
5. Bot reloads configuration automatically

## External Dependencies

### Required Services
- **Discord API**: Core bot functionality, OAuth2, monetization
- **PostgreSQL Database**: Primary data persistence (via DATABASE_URL)
- **Roberts Space Industries Website**: Verification data source

### Node.js Dependencies
- `express`: Web server framework
- `passport-discord`: Discord OAuth2 authentication
- `ejs`: Template engine for web views
- `helmet`: Security middleware
- `prismarine-auth`: Minecraft integration (optional feature)

### Python Dependencies
- `discord.py`: Discord bot framework
- `psycopg2-binary`: PostgreSQL database adapter
- `beautifulsoup4`: HTML parsing for RSI scraping
- `aiohttp`: Async HTTP client for external API calls

## Deployment Strategy

### Multi-Process Architecture
**Problem**: Need to run both Discord bot and web server simultaneously
**Solution**: Independent process management with shared database layer
**Benefits**: Service isolation, independent scaling, separate error handling

### Environment Configuration
- Discord bot token and application credentials
- Database connection strings (PostgreSQL primary, SQLite fallback)
- OAuth2 credentials for web dashboard
- Session secrets and security configurations

### Service Dependencies
- Bot service can run independently without web dashboard
- Web dashboard requires bot database access for real-time status
- Both services share PostgreSQL database for configuration sync
- Automatic fallback to SQLite for development environments

### Monitoring and Health Checks
- Real-time bot process monitoring via web dashboard
- Database health checking with automatic fallback
- Discord API status integration for service health
- Automated restart mechanisms for service reliability