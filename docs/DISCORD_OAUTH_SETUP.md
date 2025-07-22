# Discord OAuth2 Setup Guide

## Required Discord Developer Portal Configuration

### 1. Access Discord Developer Portal
- Go to https://discord.com/developers/applications
- Select your existing bot application (or create a new one if needed)

### 2. Configure OAuth2 Settings
Navigate to **OAuth2 > General** in your application:

#### Client Information
- **Client ID**: Copy this value (already available from your bot)
- **Client Secret**: Generate and copy this value (keep it secure!)

#### Redirects
Add this exact redirect URL:
```
https://starcitizen-draw08467.replit.app/auth/discord/callback
```

### 3. OAuth2 Scopes Required
In **OAuth2 > URL Generator**, select these scopes:
- `identify` - Access to user's basic account info
- `guilds` - Access to user's guild list and permissions

### 4. Environment Variables Needed
Add these to your Replit Secrets:

```bash
DISCORD_CLIENT_ID=1340378958577680446
DISCORD_CLIENT_SECRET=your_client_secret_here
DISCORD_REDIRECT_URI=https://starcitizen-draw08467.replit.app/auth/discord/callback
SESSION_SECRET=your_secure_random_string_here
```

### 5. Bot Permissions Required
Your bot needs these permissions in servers:
- `Manage Roles` (268435456)
- `Read Messages` (1024)
- `Send Messages` (2048)
- `Manage Messages` (8192)
- `Read Message History` (65536)

### 6. Security Notes
- Keep CLIENT_SECRET secure and never expose it publicly
- Use a strong SESSION_SECRET (generate with: `node -e "console.log(require('crypto').randomBytes(64).toString('hex'))"`)
- The redirect URI must match exactly what's configured in Discord

### 7. Testing the OAuth2 Flow
1. Visit your website homepage
2. Click "Login with Discord" 
3. Authorize the application
4. You'll be redirected to the dashboard
5. Select a server you manage to configure the bot

## OAuth2 Flow Explanation

1. **User clicks "Login with Discord"** → Redirects to Discord OAuth2
2. **User authorizes application** → Discord redirects back with auth code
3. **Server exchanges code for tokens** → Gets access token and user info
4. **User session created** → Stores user data and guild permissions
5. **Dashboard access granted** → User can manage their servers

## Dashboard Features
- View all Discord servers where user has "Manage Server" permission
- Configure bot settings for each server
- View verification statistics and logs
- Manage server-specific bot features
- Real-time status monitoring

## Security Features
- Session-based authentication with secure cookies
- Permission validation on every request
- CSRF protection through session tokens
- Secure token storage with automatic expiration
- Rate limiting on authentication endpoints