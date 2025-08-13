# CARTEL Discord Bot Project

## Overview
The CARTEL Discord bot is a comprehensive ecosystem for Star Citizen organizations. It provides advanced verification, licensing, cryptocurrency mechanics, status monitoring, sticky messages, and a web dashboard. Its primary purpose is to offer a complete guild management solution, enhancing community engagement and operational efficiency within Star Citizen. The project aims to deliver a robust, scalable, and user-friendly platform with high market potential in the gaming community.

## User Preferences
Preferred communication style: Simple, everyday language.

## Recent Changes (August 13, 2025)
✓ **VERIFICATION MODAL FLOW IMPROVED**: Connect button now opens modal immediately, verification check happens after user submits their handle
✓ **ALREADY VERIFIED DISPLAY**: Shows user's current RSI handle when they're already verified (e.g., "@dreadxvii")
✓ **SCBOT VERIFICATION FLOW FIXED**: Modal submission now properly checks verification status and displays "You are already verified with RSI handle: @dreadxvii" message
✓ **STAR CITIZEN UPDATE TRACKER RUNNING**: Successfully configured with proper Discord token and all 10 workflows operational
✓ **LOOTBOX SYSTEM COMPLETELY OVERHAULED**: Restructured with 3 tier-based lootboxes containing authentic gaming prizes with progressively valuable real money items
✓ **TIERED PRIZE SYSTEM IMPLEMENTED**: Initiates Case (basic tier), Noble/Patron Case (premium tier), Staff Team Case (exclusive tier) with increasing real money value
✓ **27 AUTHENTIC GAMING PRIZES**: Added latest Steam games, Discord Nitro subscriptions, Star Citizen aUEC currency, and Steam gift cards with proper value progression
✓ **ROLE-RESTRICTED LOOTBOXES**: Each lootbox tier requires specific Discord roles for access control and premium prize distribution
✓ **DATABASE CONSTRAINTS FIXED**: Resolved lootbox_daily_limits foreign key constraint issues and verified users column mismatch errors
✓ **SPINNING ANIMATION CONFIRMED**: Casino-style wheel animation (https://files.catbox.moe/w9u2jk.gif) active during lootbox openings
✓ **PERFECT VERIFICATION**: RSI verification working flawlessly with "dreadxvii | Colonel" nickname format
✓ **ALL 10 WORKFLOWS RUNNING**: Complete Discord bot ecosystem operational with proper database connections
✓ **PRICE REFRESH TEMPLATE ROTATION**: Server name rotation system working with crypto price templates
✓ Fixed SCBot panel message ID to match current Discord message (1405061867713593434)
✓ Fixed database column mismatch (sc_handle vs rsi_handle) causing verification failures
✓ Fixed verification code scope errors in connect button functionality
✓ Confirmed lootbox system working with 3 CARTEL cases and proper role restrictions
✓ Fixed price refresh system Unicode symbol detection for crypto prices in server names
✓ Replaced old server names with new crypto templates using placeholders ({btc_price}, {eth_price}, etc.)
✓ Enhanced SCBot connect button error handling for expired interactions
✓ All Discord bot workflows now running successfully with proper error handling
✓ Fixed verification database async/sync calling issues in SCBot panel verification flow
✓ Corrected variable scope errors in modal error handling for proper retry functionality
✓ Successfully restarted all 10 workflows with proper database connections and environment variables
✓ Fixed critical database column mismatch (discord_id vs user_id) in verification queries
✓ Removed non-existent is_active column check from verified_users table query
✓ SCBot panel automatically recreated with current Star Citizen events integration
✓ Enhanced verification code detection with multiple search patterns and detailed logging
✓ Added bio section specific searching and HTML entity escape handling for robust code detection
✓ Fixed slash command registration - all commands including /unverify now properly synced (21 commands total)
✓ Simplified verification success messages to show only "✅ Verification Complete!" removing complex text
✓ Removed problematic "join discord.gg/cartel" field name from verification confirmation display
✓ **VERIFICATION SYSTEM COMPLETELY FIXED**: Fixed database column reference errors (removed non-existent verified_role_name)
✓ **ROLE ASSIGNMENT ENABLED**: Fixed guild configuration to properly assign verification role (ID: 1382516939598987287)
✓ **NICKNAME SETTING ENABLED**: Enabled force_nicknames and updated format to {rsi_handle} | {display_title}
✓ **DATABASE CORRECTIONS**: Fixed all database insertion and query errors preventing role assignment and nickname updates
✓ **VERIFICATION CHECK FIXED**: Fixed is_user_verified method to check correct verified_users table instead of sc_verifications
✓ **RECENT GIVEAWAYS BUTTON**: Confirmed Recent Giveaways button is properly implemented in 12 Hour Verification Announcements system
✓ **PERSISTENT VIEWS**: All persistent views including GiveawayView are properly registered and working
✓ **SCBOT CONNECT BUTTON WORKING**: Confirmed Connect button in SCBot panel is functioning correctly - it detects unverified users and opens modal
✓ **VERIFICATION DATABASE QUERIES**: Database verification checks are working properly, returning correct verification status
✓ **FIXED MODAL INTERACTION**: Fixed "Interaction has already been acknowledged" error in SCBot Connect button
✓ **ENHANCED ERROR HANDLING**: Added proper interaction state checking with is_done() to prevent response conflicts
✓ **IMPROVED BUTTON FLOW**: Connect button now properly opens modal and shows profile confirmation with Yes/No buttons
✓ **VERIFIED USERS COMMAND FIXED**: Fixed database column references from verified_at to verification_date resolving retrieval errors
✓ **LOOTBOX "0 PRIZES" ISSUE RESOLVED**: Fixed database table mismatch causing lootboxes to show "0 different prizes"
✓ **PARTIAL NAME MATCHING**: Added support for shortened lootbox names (e.g., "Noble/Patron Case" finds "CARTEL Noble/Patron Case")
✓ **IMPROVED DISCORD TIMEOUTS**: Enhanced interaction handling to prevent "Unknown interaction" errors
✓ **RARITY DISPLAY FIXED**: Added missing emoji configuration for proper rarity odds display with colored indicators
✓ **DEBUG ENHANCEMENT**: Added comprehensive logging to track prize loading and identify issues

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
A rebuilt Star Citizen verification system with reliable RSI handle validation, profile scraping, verification code confirmation, and RSI display title extraction. The system automatically sets Discord nicknames to `{rsi_handle} | {display_title}` format when display titles are available, falling back to just the RSI handle when no display title is found.

#### 4. Database Management
Supports multi-database environments (PostgreSQL and SQLite) with automated migration capabilities and audit trails, ensuring data integrity and scalability.

#### 5. Licensing System
Manages premium features through direct integration with Discord's native payment system, facilitating automated license generation and delivery.

#### 6. Enhanced Membership Screening System
Sophisticated Discord membership application filtering that automatically denies users without mutual servers or friends with existing guild members. The system analyzes social connections between applicants and current guild members across all servers the bot can access. Features comprehensive logging, configurable connection thresholds, and whitelist/blacklist management for advanced server security.

#### 7. Lootbox System
Role-restricted lootbox mechanics with 58 meaningful Discord/Gaming prizes across 6 rarity tiers. Features spinning animations, AI-generated artwork, and proper database schema. Includes bot manager commands for resetting user daily limits and an automatic direct message system for prize delivery.

### System Design Choices
-   **UI/UX Decisions**: Responsive web interface design for the management dashboard. Emphasis on clear, color-coded embeds for Discord notifications. Persistent views are used for interactive elements like buttons. Lootbox system includes interactive Discord UI and detailed prize card views with proper styling.
-   **Technical Implementations**: Utilizes web scraping for dynamic content (RSI, Star Citizen updates), real-time data fetching for cryptocurrency prices and city monitoring, and dynamic image generation for rank cards. Multi-layered deduplication systems prevent redundant notifications. Automated membership screening with mutual server verification and comprehensive audit trails. Includes advanced military and elite aircraft tracking with real-time transponder data and AI-powered validation, multi-language server description rotation, comprehensive update tracking for Star Citizen and Lunar Client, and a robust ticketing system with cryptocurrency verification.
-   **Reliability & Security**: Employs multi-process architecture for deployment stability, comprehensive error handling, AI-powered diagnostics, and secure OAuth2 implementation with input validation and rate limiting. Includes a centralized error logging system that sends all critical errors, bugs, crashes, and issues to a dedicated Discord channel with full context and tracebacks. All workflows run continuously with automatic restart capabilities.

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

## Recent Enhancements (August 2025)

### Lootbox System WINNER Banner Fixes
- **Banner Style Redesign**: Black background with pink outline and white text for optimal contrast and visibility
- **Clean Bold Text**: 26px font using system bold fonts (DejaVu-Bold/Liberation-Bold/Ubuntu-Bold) with simple white text on solid black background
- **Size Optimization**: 160x40px banner perfectly sized for visibility without overwhelming the interface
- **Enhanced Positioning**: Improved `winning_card_x` alignment logic with off-screen detection for consistent placement
- **Improved Display Timing**: Banner appears at progress >= 0.60 for better visibility during animations
- **DM Prize Delivery**: Automatic direct message system sends detailed prize information after winner display

### Lootbox Animation Theme System Enhancements (August 13, 2025)
- **Enhanced Theme Management**: Added support for adding and removing themes via `/lootbox_theme` command
- **Bot Manager Commands**: New `/add_animation_theme` command for creating themes with Bot Manager permissions
- **Black Background Default**: Changed default background to pure black (0,0,0,255) for optimal layering
- **Proper Theme Layering**: New themes automatically positioned behind spinning animation to prevent drawing function interference
- **Cleared Legacy Themes**: Removed all existing themes to start fresh with proper black background implementation
- **Theme Validation**: Added image URL validation and permission checks for theme management
- **Database Cleanup**: Animation themes table cleared and reconfigured with black background defaults