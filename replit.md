# CARTEL Discord Bot Project

## Overview
The CARTEL Discord bot is a comprehensive ecosystem for Star Citizen organizations. It provides advanced verification, licensing, cryptocurrency mechanics, status monitoring, sticky messages, and a web dashboard. Its primary purpose is to offer a complete guild management solution, enhancing community engagement and operational efficiency within Star Citizen. The project aims to deliver a robust, scalable, and user-friendly platform with high market potential in the gaming community.

## User Preferences
Preferred communication style: Simple, everyday language.

## System Architecture

### Hybrid Multi-Service Architecture
The system employs a hybrid multi-service architecture comprising independent yet interconnected components:
-   **Discord Bot Service**: A Python-based service utilizing `discord.py` for real-time Discord interactions.
-   **Web Management Service**: A Node.js/Express application for administrative interfaces and advanced configuration.
-   **Database Layer**: Primarily PostgreSQL, with SQLite serving as a fallback.
-   **Authentication System**: Discord OAuth2 for secure web dashboard access.

This separation ensures the Discord bot remains lightweight and focused, while providing rich web interfaces for complex configuration and management tasks. It also facilitates independent scaling and maintenance.

### Core Technology Stack
-   **Backend Languages**: Python 3.11+ (for the Discord bot) and Node.js/TypeScript (for web services).
-   **Database**: PostgreSQL for production environments and SQLite for development/backup.
-   **Web Framework**: Express.js, leveraging EJS for templating.
-   **Authentication**: Passport.js with Discord OAuth2 strategy.
-   **Discord Integration**: `discord.py`, featuring robust slash commands and persistent views.

### Key Components

#### 1. Discord Bot Core
Handles all main Discord interactions and features, including Star Citizen RSI profile verification, premium licensing integration with Discord's native monetization, real-time service status monitoring, and a comprehensive slash command system.

#### 2. Web Management Dashboard
An administrative interface for bot configuration and monitoring, featuring Discord OAuth2 authentication, real-time bot status, and a responsive UI with security measures.

#### 3. Verification Engine
A rebuilt Star Citizen verification system (`utils/working_sc_verification.py`) with reliable RSI handle validation, profile scraping, verification code confirmation, and RSI display title extraction. The system automatically sets Discord nicknames to `{rsi_handle} | {display_title}` format when display titles are available (e.g., "dreadxvii | Bounty Hunter"), falling back to just the RSI handle when no display title is found.

#### 4. Database Management
Supports multi-database environments (PostgreSQL and SQLite) with automated migration capabilities and audit trails, ensuring data integrity and scalability.

#### 5. Licensing System
Manages premium features through direct integration with Discord's native payment system, facilitating automated license generation and delivery.

#### 6. Enhanced Membership Screening System
Sophisticated Discord membership application filtering that automatically denies users without mutual servers or friends with existing guild members. The system analyzes social connections between applicants and current guild members across all servers the bot can access. Features comprehensive logging, configurable connection thresholds, and whitelist/blacklist management for advanced server security.

### System Design Choices
-   **UI/UX Decisions**: Responsive web interface design for the management dashboard. Emphasis on clear, color-coded embeds for Discord notifications. Persistent views are used for interactive elements like buttons.
-   **Technical Implementations**: Utilizes web scraping for dynamic content (RSI, Star Citizen updates), real-time data fetching for cryptocurrency prices and city monitoring, and dynamic image generation for rank cards. Multi-layered deduplication systems prevent redundant notifications. Automated membership screening with mutual server verification and comprehensive audit trails.
-   **Feature Specifications**: Includes advanced military and elite aircraft tracking with real-time transponder data and AI-powered validation, multi-language server description rotation, comprehensive update tracking for Star Citizen and Lunar Client, and a robust ticketing system with cryptocurrency verification.
-   **Lootbox System**: Role-restricted lootbox mechanics with 58 meaningful Discord/Gaming prizes across 6 rarity tiers. Features spinning animations, AI-generated artwork, and proper database schema using `lootboxes` and `lootbox_items` tables with correct foreign key constraints. Includes bot manager commands for resetting user daily limits.
-   **Reliability & Security**: Employs multi-process architecture for deployment stability, comprehensive error handling, AI-powered diagnostics, and secure OAuth2 implementation with input validation and rate limiting.

## External Dependencies

### Discord Integration
-   `discord.py`
-   Discord OAuth2
-   Discord Monetization

### Star Citizen & Gaming APIs
-   RSI Website (via web scraping)
-   StarCitizen-API
-   Minecraft Realms

### Data Sources & APIs
-   OpenWeatherMap API
-   CoinGecko API
-   ADS-B Exchange Premium API
-   OpenSky Network API
-   Aviation Edge API
-   MarineTraffic API
-   MyShipTracking
-   AISHub
-   Etherscan API
-   Google Images API
-   MediaWiki REST API
-   Airframes.org
-   JetNet
-   FlightRadar24
-   FlightAware
-   Planespotters.net
-   DJI Newsroom, Downloads, Enterprise, Developer
-   Star Citizen Wiki API
-   starcitizen.events API
-   GitHub
-   developertracker.com
-   SteamGridDB
-   Steam Web API

### AI Services
-   OpenAI (GPT-4o)
-   Anthropic (Claude Sonnet 4)
-   Together AI (Llama-3)
-   Groq (Llama-3.1)
-   Google (Gemini Pro)

### Database Systems
-   PostgreSQL (often via Neon serverless)
-   SQLite
-   psycopg2

### Web Technologies
-   Express.js
-   Passport.js
-   EJS
-   Helmet

### Other Libraries
-   BeautifulSoup
-   PIL (Pillow)
-   trafilatura

## Recent Changes (August 12, 2025)

### Centralized Error Logging System
- Implemented comprehensive error logging system that sends all critical errors, bugs, crashes, and issues to Discord channel (ID: 1404700513026441348)
- Added error logger to all workflows with severity levels (WARNING, ERROR, CRITICAL, CRASH)
- Automatic error reporting with full context, tracebacks, and workflow identification
- Color-coded error embeds for immediate visibility and response

### Bitcoin Server Name Flag Update
- Changed Bitcoin price display flag from US flag 🇺🇸 to Monaco flag 🇲🇨
- Updated server name template: "🇲🇨 CARTEL • 𝗯𝘁𝗰 {btc_price}" 
- Price refresh workflow now displaying Monaco flag correctly
- Server name rotation now working properly through all 5 cryptocurrency-themed names

### Display Title Extraction & Role Assignment Fix
- **CRITICAL FIX (August 12, 2025)**: Comprehensive verification system repair
- ✅ **Role Assignment Fixed**: Resolved database cursor errors preventing role assignment
  - Updated all database methods to use fresh connections instead of persistent cursors
  - Fixed "cursor already closed" errors that blocked verification role assignment
  - Verification role (ID: 1382516939598987287) now properly assigned
- ✅ **Badge Data Preservation Fixed**: Created `get_api_data_with_verification()` method
  - API data (badge: "Bounty Hunter") now properly merged with HTML profile data
  - Fixed badge field extraction to preserve Star Citizen titles instead of generic "Profile" text
  - Enhanced nickname logic to prioritize API badge data over HTML-scraped fallbacks
- ✅ **Database Query Enhancement**: Added comprehensive debugging for role lookup
  - Verification role properly configured in database and now successfully assigned
- ✅ **FINAL FIX (August 12, 2025)**: Nickname Setting Implementation
  - Added automatic nickname setting during verification completion
  - Nicknames now properly set to "{rsi_handle} | {display_title}" format (e.g., "dreadxvii | Bounty Hunter")
  - Falls back to just RSI handle if no display title found
  - Includes comprehensive error handling for nickname permission issues

### Lootbox System Fixes
- ✅ Fixed missing module import error for `utils.prize_card_views_new`
- ✅ Created proper prize card views system with interactive Discord UI and dropdown selection
- ✅ Fixed Discord form validation error (400 Bad Request) by implementing proper select menu options
- ✅ **RESOLVED: WINNER banner positioning errors (Final Fix - August 12, 2025)**
  - Fixed incorrect banner positioning that showed WINNER on wrong card during animation
  - **ENHANCED (August 12, 2025)**: Made WINNER banner more reliable and aggressive
  - Updated logic to show WINNER banner at progress >= 0.85 with wider distance tolerance (< 150px) OR progress >= 0.95 OR when fully stopped (progress >= 1.0)
  - Banner now appears earlier and more consistently in final animation phase
  - **CRITICAL FIX**: Removed `banner_x = max(5, banner_x)` line that forced banner to left edge (5px from left)
  - WINNER banner now stays properly centered over winning card with gold outline in all cases
  - **MAJOR FIX (August 12, 2025)**: Removed duplicate `create_animated_gif` method causing inconsistent animations
  - Eliminated first implementation (simple 200ms timing) that lacked proper WINNER banner display timing
  - Kept only advanced implementation with variable frame timing and 3-second pause for consistent WINNER text display
  - **ENHANCED WINNER BANNER (August 12, 2025)**: Made WINNER text display more aggressive and reliable
  - Reduced progress threshold from 0.85 to 0.80 with increased distance tolerance (200px from center)
  - Added earlier indicator activation starting at progress 0.20 instead of 0.30
  - **REAL MONEY PRIZE ADJUSTMENT (August 12, 2025)**: Reduced all real money prize drop rates by 90%
  - Steam Gift Cards, PlayStation Cards, Bitcoin, consoles, and other cash prizes now 10x harder to obtain
  - Updated database with new drop rates: Steam Deck (0.0000%), Bitcoin 0.1 BTC (0.0000%), gift cards (0.0002-0.002%)
  - **CRITICAL WINNER BANNER FIX (August 12, 2025)**: Implemented complete WINNER banner display in animation frames
  - Fixed incomplete `create_reel_frame` method that was missing WINNER banner logic
  - WINNER banner now properly displays above winning card during final animation phase (progress >= 0.80)
  - Golden banner with "WINNER!" text appears consistently when animation completes
- ✅ **RESOLVED: Visual bleeding in winner display borders (Final Fix - August 12, 2025)**
  - Fixed border bleeding around rounded card corners in both animation cards and winner display screenshots
  - Applied proper margin calculations (`border_margin = border_width // 2 + 2`) to all border drawing locations
  - Updated border positioning in both `draw_item` function (animation cards) and winning card highlight borders
  - Borders now drawn within card boundaries using proper margin offsets to prevent bleeding outside rounded corners
  - Consistent visual quality across all lootbox card displays
- ✅ **RESOLVED: Daily limit enforcement bug (CRITICAL FIX - August 12, 2025)**
  - Fixed PostgreSQL transaction state errors that prevented daily limit counters from updating
  - Updated `check_daily_limit` and `increment_daily_opens` functions with autocommit functionality
  - Resolved "current transaction is aborted, commands ignored until end of transaction block" errors
  - Replaced problematic `get_db_connection` method calls with direct PostgreSQL connections
  - **FINAL FIX**: Corrected foreign key constraint from `lootbox_configs` to `lootboxes` table
  - Fixed SQL upsert logic with proper INSERT/UPDATE handling to prevent constraint violations
  - **Confirmed working**: Database shows users properly limited to 10 daily opens per lootbox
  - Daily limits now properly reset at midnight and enforce the 10-opening restriction
- ✅ Enhanced `create_gradient_background` method with proper radius parameter handling
- ✅ Resolved synchronous/asynchronous initialization conflicts in Discord UI components
- ✅ Lootbox system now running error-free with professional card generation and proper form validation

### Bot Manager Commands Enhancement
- ✅ Added `/resetdaily` command to both Main Discord Bot and Isolated Lootbox Bot
- Command allows administrators and users with Manage Roles permissions to reset user daily lootbox limits
- Supports resetting all lootboxes or specific lootbox by name for targeted management
- Includes proper error handling, validation, and lifecycle channel notifications
- Command available in both bot instances for convenience and redundancy

### System Architecture Improvements
- All 10 workflows running continuously with automatic restart capabilities
- City rotation working perfectly (rotating every 4 minutes through global cities)
- Cache cleanup system preventing disk space issues
- Centralized error monitoring across all services