# CARTEL Discord Bot Project

## Overview
The CARTEL Discord bot is a comprehensive ecosystem for Star Citizen organizations, providing advanced verification, licensing, cryptocurrency mechanics, status monitoring, sticky messages, and a web dashboard. Its purpose is to offer a complete guild management solution, enhancing community engagement and operational efficiency within Star Citizen. The project aims to deliver a robust, scalable, and user-friendly platform with high market potential in the gaming community.

## Recent Changes (August 2025)
- **Enhanced Star Citizen Verification System (Aug 11)**: Implemented comprehensive verification lifecycle management with automatic role assignment, nickname synchronization, and lifecycle event logging. System now assigns verification roles set via `/setrole` command, updates Discord nicknames to RSI handles with extracted display titles from Star Citizen profiles (e.g., "Bounty Hunter"), and sends detailed notifications to lifecycle events channel (ID: 1328948377810894858). Added `/unverify` command for bot managers to remove verification status with automatic role removal and nickname reset. Enhanced profile data extraction with comprehensive title/rank patterns including Star Citizen occupations and organization ranks.
- **Comprehensive Star Citizen Update Tracker (Aug 10)**: Implemented complete SC update monitoring system with AI-enhanced processing using 5 AI APIs (OpenAI GPT-4o, Anthropic Claude, Google Gemini Pro, Groq, Together AI). System monitors all updates every 5 minutes including versions (LIVE/PTU/EPTU), developer posts with RSI avatars, comm-link posts, ship updates, CCU changes, and price modifications. Features authentic data sources (Star Citizen Wiki API, starcitizen-api.com, DeveloperTracker.com), comprehensive Discord embeds with Unix timestamps, and automated change detection with hash-based deduplication.
- **Military-Grade World Map System (Aug 9)**: Implemented geographically accurate, dark military-style world map generator using all 5 AI APIs (OpenAI GPT-4o, Anthropic Claude, Google Gemini Pro, Groq, Together AI). System generates tactical-grade maps at 900x450 resolution with authentic continent outlines based on real cartographic data, sharp modern day/night indicators, and AI-powered tactical descriptions. File sizes increased to 51.9KB (1075% improvement) indicating dramatically enhanced detail and professional military aesthetics. Features precise coordinate positioning, multi-layered topographic rendering, military grid overlays, and enhanced anti-aliasing for crystal-clear visual quality.
- **World Map Visual Enhancement (Aug 9)**: Replaced blocky rectangular country borders with clean minimalist continent shapes using smooth ellipses. World map now displays professional continent outlines (North America, South America, Europe, Africa, Asia, Australia) with dynamic city highlighting in bright yellow (daytime) or steel blue (nighttime), served via proper HTTPS URLs for Discord embed compatibility.
- **City Monitor Enhancement (Aug 9)**: Removed large image from city monitor embed and implemented dynamic world map generator with day/night city highlighting. System now generates clean embeds without broken external images, with optional world map API endpoint available at `/api/world-map` for future visual enhancements.
- **Server Background Rotation System Fix (Aug 9)**: Fixed server splash rotation by migrating from broken ibb.co URLs to local crab raw background images. System now automatically rotates between 10 high-quality crab backgrounds every 20 minutes with lifecycle notifications to Discord channels. Successfully tested with proper image loading, Discord API integration, and database tracking.
- **SCBot Verification System Fix (Aug 9)**: Fixed critical verification completion bug where users received verification code confirmation but no success message. Added missing database insertion logic to properly save verified users and complete the verification process.
- **Unicode Server Name Styling Fix (Aug 9)**: Updated price refresh templates to use proper Unicode math bold characters (𝗹𝘁𝗰, 𝘀𝗼𝗹, etc.) instead of regular text for cryptocurrency symbols in server names.
- **Lootbox System Fix (Aug 9)**: Fixed "An error occurred while viewing lootboxes" error by properly handling null guild IDs and adding missing prize management methods
- **UEE Citizen Record Fix (Aug 9)**: Fixed missing # symbol in citizen records display - now shows Ghost (#48504) instead of Ghost (48504)
- **Enhanced Game Artwork System**: Complete integration of SteamGridDB and Steam Web API for authentic game banner images in giveaway system. Updated Battlefield 6 to correct Steam App ID (2807960), The Crew Motorfest to App ID (2698940), with high-quality SteamGridDB hero banners, Steam Store capsule images, and authentic Discord Nitro/Nameplate assets from official sources
- **Authentic Discord Collectibles Integration**: Comprehensive scraping of Discord's official store and documentation to extract authentic nameplate and decoration examples. Discovered 9 nameplate assets, 27 decoration assets, and 478 supporting images from official Discord sources including blog announcements, branding kit, and feature pages
- **Discord Asset Management**: Created `AuthenticDiscordCollectibles` service managing real Discord collectibles with official banner images, seasonal collections (Halloween decorations), gift-exclusive items (Freshly Picked), and verified CDN sources (cdn.prod.website-files.com, cdn.discordapp.com)
- **Authentic Asset Integration**: Replaced all generated artwork with real game banners from Steam CDN, SteamGridDB community artwork, SeekLogo Discord Nitro PNGs, and official Discord brand assets. Giveaway system now displays authentic $319.91 worth of prizes with proper game artwork
- **API Enhancement**: Added SteamGridDB API and Steam Web API keys for premium artwork access, enabling header, capsule, hero, icon, and logo image types from authorized sources
- **SCBot Verification System**: Complete rebuild with authentic RSI profile data, proper UEE citizen record formatting with # prefix (#48504), markdown RSI handle display (@wraith), and comprehensive error handling for non-existent handles
- **Verification Panel Updates**: Updated requirements formatting from "MUST BE/MUST HAVE A" to clean "—" dashes, "GAME PACKAGE" to "Game Package", and "VERIFIED" to "Reputable on Spectrum" with direct links
- **Enhanced Verification UI**: Added custom emoji <:0btn:1403283903648764001> to Verify button (bio verification step) while preserving original <:0connect:1403284436996460614> emoji for Connect button
- **Smart Verification Error Handling**: Implemented new code generation within same embed on verification failure - eliminates separate ephemeral messages and provides seamless retry experience
- **RSI Handle Sync**: Automatic Discord nickname synchronization with RSI handle upon successful verification
- **Panel Update Commands**: Added /update_scbot_panel command for quick updates to specific verification panels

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
Handles all main Discord interactions and features, including a completely rebuilt Star Citizen RSI profile verification system with working web scraping, premium licensing integration with Discord's native monetization, real-time service status monitoring, and a comprehensive slash command system.

#### 2. Web Management Dashboard
An administrative interface for bot configuration and monitoring, featuring Discord OAuth2 authentication, real-time bot status, and responsive UI with security measures.

#### 3. Verification Engine
Features a completely rebuilt Star Citizen verification system (`utils/working_sc_verification.py`) with reliable RSI handle validation, profile scraping, and verification code confirmation. Built from scratch to replace broken legacy system.

#### 4. Database Management
Supports multi-database environments (PostgreSQL and SQLite) with automated migration capabilities and audit trails, ensuring data integrity and scalability.

#### 5. Licensing System
Manages premium features through direct integration with Discord's native payment system, facilitating automated license generation and delivery.

#### 6. Enhanced Membership Screening System
Sophisticated Discord membership application filtering that automatically denies users without mutual servers or friends with existing guild members. The system analyzes social connections between applicants and current guild members across all servers the bot can access. Features comprehensive logging, configurable connection thresholds, and whitelist/blacklist management for advanced server security. Supports both mutual server and mutual friend validation with existing community members.

### System Design Choices
-   **UI/UX Decisions**: Responsive web interface design for the management dashboard. Emphasis on clear, color-coded embeds for Discord notifications. Persistent views are used for interactive elements like buttons.
-   **Technical Implementations**: Utilizes web scraping for dynamic content (RSI, Star Citizen updates), real-time data fetching for cryptocurrency prices and city monitoring, and dynamic image generation for rank cards. Multi-layered deduplication systems prevent redundant notifications. Automated membership screening with mutual server verification and comprehensive audit trails.
-   **Feature Specifications**: Includes advanced military and elite aircraft tracking with real-time transponder data and AI-powered validation, multi-language server description rotation, comprehensive update tracking for Star Citizen and Lunar Client, and a robust ticketing system with cryptocurrency verification.
-   **Reliability & Security**: Employs multi-process architecture for deployment stability, comprehensive error handling, AI-powered diagnostics, and secure OAuth2 implementation with input validation and rate limiting.

## External Dependencies

### Discord Integration
-   `discord.py`: Primary framework for Discord bot development.
-   Discord OAuth2: For user authentication on the web dashboard.
-   Discord Monetization: For native payment processing and premium feature management.

### Star Citizen & Gaming APIs
-   RSI Website: Main source for Star Citizen profile and organization verification (via web scraping).
-   StarCitizen-API: Fallback for status monitoring.
-   Minecraft Realms: For automated invitations and integration.

### Data Sources & APIs
-   OpenWeatherMap API: For real-time weather data in city monitoring.
-   CoinGecko API: For live cryptocurrency price data.
-   ADS-B Exchange Premium API: For comprehensive military and civilian aircraft tracking.
-   OpenSky Network API: Secondary source for real-time aircraft data.
-   Aviation Edge API: For military and civilian aircraft data.
-   MarineTraffic API, MyShipTracking, AISHub: For naval vessel tracking.
-   Etherscan API: For Ethereum wallet verification.
-   Google Images API: For high-quality aircraft imagery.
-   MediaWiki REST API: For authenticated access to Wikipedia Commons images.
-   Airframes.org, JetNet, FlightRadar24, FlightAware, Planespotters.net: For cross-referencing aircraft data.
-   DJI Newsroom, Downloads, Enterprise, Developer: For DJI product updates.
-   Star Citizen Wiki API, starcitizen.events API: For Star Citizen content tracking.
-   GitHub: For Lunar Client updates.
-   developertracker.com: For Star Citizen developer posts.

### AI Services
-   OpenAI (GPT-4o)
-   Anthropic (Claude Sonnet 4)
-   Together AI (Llama-3)
-   Groq (Llama-3.1)
-   Google (Gemini Pro)

### Database Systems
-   PostgreSQL: Primary production database (often managed via Neon serverless).
-   SQLite: Used for development and specific components like lootbox visual data.
-   psycopg2: PostgreSQL adapter for Python.

### Web Technologies
-   Express.js: Web server framework.
-   Passport.js: Authentication middleware.
-   EJS: Server-side templating.
-   Helmet: For setting security HTTP headers.

### Other Libraries
-   BeautifulSoup: For web scraping.
-   PIL (Pillow): For image manipulation (e.g., rank cards).
-   trafilatura: For reliable web scraping of content.