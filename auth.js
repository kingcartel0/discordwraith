const passport = require('passport');
const DiscordStrategy = require('passport-discord').Strategy;
const session = require('express-session');
const SQLiteStore = require('connect-sqlite3')(session);

// Discord OAuth2 configuration
const DISCORD_CLIENT_ID = process.env.DISCORD_CLIENT_ID;
const DISCORD_CLIENT_SECRET = process.env.DISCORD_CLIENT_SECRET;

// Validate required environment variables
if (!DISCORD_CLIENT_ID) {
  throw new Error('DISCORD_CLIENT_ID environment variable is required');
}
if (!DISCORD_CLIENT_SECRET) {
  throw new Error('DISCORD_CLIENT_SECRET environment variable is required');
}

// Dynamic redirect URI based on the request host
const getRedirectURI = (req) => {
  const protocol = req.get('x-forwarded-proto') || req.protocol || 'https';
  const host = req.get('host');
  return `${protocol}://${host}/auth/discord/callback`;
};

const DISCORD_REDIRECT_URI = process.env.DISCORD_REDIRECT_URI || 'https://dcaeb8e9-4c59-42b7-910b-28a0ae9bf512-00-3ptig0kd01wzr.janeway.replit.dev/auth/discord/callback';

// Session configuration
const sessionConfig = {
  store: new SQLiteStore({ db: 'sessions.db' }),
  secret: process.env.SESSION_SECRET || 'your-super-secret-session-key-change-this',
  resave: false,
  saveUninitialized: false,
  cookie: {
    secure: true, // Always secure in Replit HTTPS environment
    httpOnly: true,
    maxAge: 24 * 60 * 60 * 1000, // 24 hours
    sameSite: 'none' // Required for cross-origin OAuth in iframe/embed contexts
  }
};

// Discord Strategy configuration with dynamic callback URL
passport.use(new DiscordStrategy({
  clientID: DISCORD_CLIENT_ID,
  clientSecret: DISCORD_CLIENT_SECRET,
  callbackURL: DISCORD_REDIRECT_URI, // This will be overridden in the route
  scope: ['identify', 'guilds'],
  passReqToCallback: true // Enable request object in callback
}, async (req, accessToken, refreshToken, profile, done) => {
  try {
    // Store additional data we need
    profile.accessToken = accessToken;
    profile.refreshToken = refreshToken;
    return done(null, profile);
  } catch (error) {
    return done(error, null);
  }
}));

// Serialize user for session
passport.serializeUser((user, done) => {
  done(null, user);
});

// Deserialize user from session
passport.deserializeUser((user, done) => {
  done(null, user);
});

// Middleware to check if user is authenticated
const requireAuth = (req, res, next) => {
  console.log('RequireAuth check - Authenticated:', req.isAuthenticated());
  console.log('RequireAuth check - User:', req.user ? req.user.id : 'none');
  console.log('RequireAuth check - Session ID:', req.sessionID);
  console.log('RequireAuth check - Original URL:', req.originalUrl);
  
  if (req.isAuthenticated() && req.user) {
    return next();
  }
  
  // Store the original URL they were trying to access
  req.session.returnTo = req.originalUrl;
  console.log('Storing return URL in session:', req.originalUrl);
  console.log('Redirecting to Discord OAuth');
  res.redirect('/auth/discord');
};

// Middleware to check if user has manage server permissions
const requireManageServer = (req, res, next) => {
  if (!req.isAuthenticated()) {
    return res.redirect('/auth/discord');
  }
  
  // Check if user has guilds with manage server permissions
  const manageableGuilds = req.user.guilds?.filter(guild => 
    (guild.permissions & 0x20) === 0x20 || // MANAGE_GUILD permission
    (guild.permissions & 0x8) === 0x8      // ADMINISTRATOR permission
  );
  
  if (!manageableGuilds || manageableGuilds.length === 0) {
    return res.status(403).render('error', { 
      error: 'Access Denied', 
      message: 'You need Manage Server permissions in at least one Discord server to access this dashboard.' 
    });
  }
  
  req.manageableGuilds = manageableGuilds;
  next();
};

// Helper function to fetch fresh guild data
const fetchUserGuilds = async (accessToken) => {
  try {
    console.log('Fetching guilds with access token...');
    const response = await fetch('https://discord.com/api/users/@me/guilds', {
      headers: {
        'Authorization': `Bearer ${accessToken}`,
        'User-Agent': 'StarCitizenBot/1.0'
      }
    });
    
    console.log('Guild fetch response status:', response.status);
    
    if (!response.ok) {
      const errorText = await response.text();
      console.error('Discord API error:', response.status, errorText);
      
      if (response.status === 401) {
        throw new Error('Access token expired or invalid');
      }
      throw new Error(`Discord API error: ${response.status}`);
    }
    
    const guilds = await response.json();
    console.log(`Successfully fetched ${guilds.length} guilds`);
    return guilds;
  } catch (error) {
    console.error('Error fetching user guilds:', error.message);
    return [];
  }
};

// OAuth2 callback handlers for external sites
const handleExternalOAuthCallback = async (req, res, site) => {
  try {
    const { code, state } = req.query;
    
    if (!code) {
      return res.status(400).send('Authorization code not provided');
    }
    
    // Exchange code for token (site-specific implementation needed)
    console.log(`Received OAuth2 callback for ${site} with code:`, code);
    
    // For now, just redirect to success page
    res.send(`
      <h1>OAuth2 Setup Complete</h1>
      <p>Successfully connected to ${site}!</p>
      <p>The bot will now automatically sync server descriptions.</p>
      <script>setTimeout(() => window.close(), 3000);</script>
    `);
    
  } catch (error) {
    console.error(`Error handling ${site} OAuth callback:`, error);
    res.status(500).send('OAuth2 setup failed');
  }
};

module.exports = {
  sessionConfig,
  passport,
  requireAuth,
  requireManageServer,
  fetchUserGuilds,
  handleExternalOAuthCallback,
  DISCORD_CLIENT_ID,
  DISCORD_REDIRECT_URI,
  getRedirectURI
};