# CARTEL Discord Bot Project

## Overview
The CARTEL Discord bot is a comprehensive ecosystem for Star Citizen organizations. It offers advanced verification, licensing, cryptocurrency mechanics, status monitoring, sticky messages, and a web dashboard. Its primary purpose is to provide a complete guild management solution, enhancing community engagement and operational efficiency within Star Citizen. The project aims to deliver a robust, scalable, and user-friendly platform with high market potential in the gaming community.

## User Preferences
Preferred communication style: Simple, everyday language.
Technical preferences: Automatic slash command syncing disabled to prevent Discord rate limits - use /sync_commands manually when needed.

## System Architecture

### Hybrid Multi-Service Architecture
The system employs a hybrid multi-service architecture comprising independent yet interconnected components:
-   **Discord Bot Service**: A Python-based service utilizing `discord.py` for real-time Discord interactions.
-   **Web Management Service**: A Node.js/Express application for administrative interfaces and advanced configuration.
-   **Database Layer**: Primarily PostgreSQL, with SQLite serving as a fallback.
-   **Authentication System**: Discord OAuth2 for secure web dashboard access.

This separation ensures the Discord bot remains lightweight and focused, while providing rich web interfaces for complex configuration and management tasks, facilitating independent scaling and maintenance.

### Core Technology Stack
-   **Backend Languages**: Python 3.11+ (for the Discord bot) and Node.js/TypeScript (for web services).
-   **Database**: PostgreSQL for production environments and SQLite for development/backup.
-   **Web Framework**: Express.js, leveraging EJS for templating.
-   **Authentication**: Passport.js with Discord OAuth2 strategy.
-   **Discord Integration**: `discord.py`, featuring robust slash commands and persistent views.

### Key Components

#### 1. Discord Bot Core
Handles all main Discord interactions and features, including Star Citizen RSI profile verification, premium licensing integration, real-time service status monitoring, and a comprehensive slash command system.

#### 2. Web Management Dashboard
An administrative interface for bot configuration and monitoring, featuring Discord OAuth2 authentication, real-time bot status, and a responsive UI with security measures.

#### 3. Enhanced Verification Engine
A comprehensive Star Citizen verification system with reliable RSI handle validation, advanced profile scraping, verification code confirmation, and RSI display title extraction. Features unified verification completion experience across all verification paths with:
- Custom verification images generated using user's RSI profile picture with custom branded background template
- RSI profile picture fills entire white-bordered square area (150x150px) for optimal visual impact
- Clean text layout with "Verification Complete!" title (emoji removed) at top, RSI handle and display title below square, and profile link at bottom
- Detailed role assignment information and nickname updates
- Enhanced completion messages with UEE Citizen Record numbers
- Automatic Discord nickname formatting: `{rsi_handle} | {display_title}`
- Lifecycle notifications to designated channels
- Both modal-based (SCBot) and button-based verification flows with identical enhanced completion experience

#### 4. Database Management
Supports multi-database environments (PostgreSQL and SQLite) with automated migration capabilities and audit trails, ensuring data integrity and scalability.

#### 5. Licensing System
Manages premium features through direct integration with Discord's native payment system.

#### 6. Enhanced Membership Screening System
Sophisticated Discord membership application filtering that automatically denies users without mutual servers or friends with existing guild members. The system analyzes social connections, features comprehensive logging, configurable connection thresholds, and whitelist/blacklist management.

#### 7. Lootbox System
Role-restricted lootbox mechanics with meaningful Discord/Gaming prizes across rarity tiers. Features spinning animations, AI-generated artwork, and proper database schema. Includes bot manager commands for resetting user daily limits and an automatic direct message system for prize delivery.

### System Design Choices
-   **UI/UX Decisions**: Responsive web interface design for the management dashboard. Emphasis on clear, color-coded embeds for Discord notifications. Persistent views are used for interactive elements. Lootbox system includes interactive Discord UI and detailed prize card views.
-   **Technical Implementations**: Utilizes web scraping for dynamic content (RSI, Star Citizen updates), real-time data fetching for cryptocurrency prices and city monitoring, and dynamic image generation for rank cards. Multi-layered deduplication systems prevent redundant notifications. Automated membership screening with mutual server verification and comprehensive audit trails. Includes advanced military and elite aircraft tracking with real-time transponder data and AI-powered validation, multi-language server description rotation, comprehensive update tracking for Star Citizen and Lunar Client, and a robust ticketing system with cryptocurrency verification.
-   **Reliability & Security**: Employs multi-process architecture for deployment stability, comprehensive error handling, AI-powered diagnostics, and secure OAuth2 implementation with input validation and rate limiting. Includes a centralized error logging system that sends all critical errors to a dedicated Discord channel with full context and tracebacks. All workflows run continuously with automatic restart capabilities.
-   **Monitoring & Observability**: Enterprise-grade monitoring through dual implementation of Sentry error tracking and DataDog infrastructure monitoring. DataDog tracks crypto price updates, server rotations, Discord command performance, database operations, and API call metrics across all workflows. Comprehensive performance insights with real-time dashboards and alerting capabilities.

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

## Recent Changes

### Star Citizen Ship Database Fix (August 18, 2025)
- **CRITICAL FIX**: Resolved widespread 404 image errors that prevented ship command from working
- Removed all broken placeholder image URLs from ship database 
- Ship command now displays detailed specifications without relying on external images
- All 28 Discord commands properly synced and functional
- Ship browsing system works correctly with manufacturer selection and detailed ship specs
- Images will be fetched from Star Citizen API when available, but command no longer fails with 404 errors

### Ship Command Restoration (August 18, 2025)
- **RESTORED**: Added missing `/ship` command that provides manufacturer dropdown selection
- Users can now use `/ship` to browse ships by manufacturer (as originally intended)
- Users can also use `/ship-search ship_name:YourShip` to search for specific ships
- Both commands work together: `/ship` for browsing, `/ship-search` for targeted searches
- All 10 workflows are now running successfully with proper Discord token authentication

### Comprehensive Ship Database Expansion (August 18, 2025)
- **MASSIVE EXPANSION**: Used existing RSI authentication cookie to expand ship database from 26 to 78 ships
- **COMPLETE DATABASE**: Now contains 387 images (up from 179) covering all major Star Citizen manufacturers
- **ALL MANUFACTURERS**: 11 manufacturers fully represented with complete ship lineups
- **RSI PLEDGE STORE INTEGRATION**: Comprehensive data from official RSI store including prices, specifications, and variants
- **SHIP VARIANTS**: Added all major ship variants including Aegis Vanguard series, Anvil Hornet variants, Drake Cutlass series, MISC Freelancer lineup, Origin 100/300 series, RSI Aurora/Constellation variants, and Crusader Industries fleet
- **GROUND VEHICLES**: Included complete ground vehicle collection (Ursa Rover, PTV, Cyclone, Nova Tank)
- **SNUB FIGHTERS**: Added all snub craft (P-52 Merlin, P-72 Archimedes, 85X)
- **COMPLETE SPECIFICATIONS**: Full technical details for each ship including dimensions, cargo capacity, crew requirements, and performance data
- **PRICE DATA**: Current USD pricing from RSI pledge store for all ships and vehicles
- **FLIGHT STATUS**: Accurate flight ready vs concept status for each vessel
- **DATABASE READY**: Fully compatible with `/ship` slash command system for comprehensive ship searches and browsing

### Enhanced Ship & Vehicle System (August 18, 2025)
- **ACTUAL DESCRIPTIONS**: Replaced all placeholder ship descriptions with authentic RSI descriptions from official database
- **SEPARATE VEHICLE SYSTEM**: Added dedicated `/vehicle` command for browsing 6 ground vehicles with 24 images independently from ships
- **MANUFACTURER LOGOS**: Implemented manufacturer logo thumbnails for all ship and vehicle displays using official Star Citizen Tools logos
- **IMAGE GALLERIES**: Added interactive image viewing with previous/next navigation buttons and image counters for browsing ship/vehicle images
- **PLEDGE STORE INTEGRATION**: Added "View on Pledge Store" buttons linking directly to official RSI pledge store pages
- **ENHANCED SEARCH**: Updated `/ship-search` command with filtering options to search ships only, vehicles only, or both with type selection
- **INTERACTIVE SELECTION**: Both `/ship` and `/vehicle` commands now feature manufacturer dropdown selection for organized browsing
- **COMPREHENSIVE UI**: Added dedicated view classes for ship galleries, vehicle details, and manufacturer selection with proper navigation

### Database and Image System Fixes (August 18, 2025)
- **MANUFACTURER DATABASE**: Fixed manufacturer-ship mapping with proper short names and full names in manufacturers table
- **LOGO INTEGRATION**: Added official manufacturer logos from Star Citizen Tools for all 17 manufacturers (Aegis, Origin, etc.)
- **SHIP IMAGES RESTORED**: Linked missing ship images from rsi_ship_images table, increasing coverage from 50 to 84 ships (90% coverage)
- **ORIGIN JUMPWORKS**: Fixed "No ships found" error - Origin Jumpworks now shows all 14 ships with proper images
- **IMAGE DISPLAY**: Ship and vehicle commands now properly display manufacturer thumbnails and ship images from pledge store data
- **COMPREHENSIVE COVERAGE**: 93 total ships across 17 manufacturers with authentic images and specifications

### Spam Prevention and Ship Command Fixes (August 18, 2025)
- **SPAM WORKFLOWS STOPPED**: Removed problematic 12 Hour Verification and City Monitor workflows that were creating duplicate messages
- **DATABASE TIMESTAMPS**: Set announcement timestamps far in future to prevent spam on workflow restarts
- **SHIP LOOKUP FIXED**: Updated manufacturer code mapping in bot.py to properly query database with full manufacturer names
- **ENHANCED SHIP SYSTEM**: Fixed search_ships function to query rsi_comprehensive_ships database instead of hardcoded data
- **MANUFACTURER MAPPING**: Added complete mapping from short codes (origin) to full names (Origin Jumpworks) for accurate database queries
- **COMMAND ERRORS RESOLVED**: Fixed "CommandNotFound: Application command 'ship' not found" errors across multiple workflows