const express = require('express');
const helmet = require('helmet');
const compression = require('compression');
const path = require('path');

const app = express();
const PORT = process.env.PORT || 5000;

// Security and compression middleware
app.use(helmet({
  contentSecurityPolicy: {
    directives: {
      defaultSrc: ["'self'"],
      styleSrc: ["'self'", "'unsafe-inline'", "https://cdnjs.cloudflare.com", "https://fonts.googleapis.com"],
      fontSrc: ["'self'", "https://fonts.gstatic.com"],
      scriptSrc: ["'self'", "'unsafe-inline'"],
      imgSrc: ["'self'", "data:", "https:"],
      connectSrc: ["'self'"]
    }
  }
}));
app.use(compression());

// Set EJS as template engine
app.set('view engine', 'ejs');
app.set('views', path.join(__dirname, 'views'));

// Static files
app.use(express.static(path.join(__dirname, 'public')));

// Bot configuration
const BOT_CONFIG = {
  name: "Star Citizen Verification Bot",
  description: "The ultimate Discord bot for Star Citizen organizations with advanced verification, licensing, and status monitoring",
  invite_url: "https://discord.com/api/oauth2/authorize?client_id=YOUR_BOT_CLIENT_ID&permissions=8&scope=bot%20applications.commands",
  features: [
    {
      title: "🔐 Advanced Verification",
      description: "Secure Star Citizen profile verification with real-time RSI profile checking",
      commands: ["/profile", "/generate_code", "/check_code"]
    },
    {
      title: "🏢 Organization Management", 
      description: "Complete server setup and organization configuration for Star Citizen communities",
      commands: ["/setup", "/setorg", "/setrole", "/setlogchannel"]
    },
    {
      title: "🎫 Licensing System",
      description: "Premium licensing with Discord monetization integration and automated delivery",
      commands: ["/generate_license", "/check_server_license", "/monetization_stats"]
    },
    {
      title: "📊 Status Monitoring",
      description: "Real-time Star Citizen server status monitoring with automatic notifications",
      commands: ["/scstatus", "/setupdateschannel", "/botstatus"]
    },
    {
      title: "👥 Member Management",
      description: "Advanced member verification tracking and role management",
      commands: ["/listverified", "/unverify", "/wipe_verifications"]
    },
    {
      title: "⚙️ Bot Administration",
      description: "Comprehensive bot management tools for administrators",
      commands: ["/add_bot_manager", "/list_bot_managers", "/restart_bot"]
    }
  ],
  all_commands: [
    { name: "/profile", description: "Start Star Citizen profile verification process", category: "Verification" },
    { name: "/generate_code", description: "Generate verification code for RSI profile", category: "Verification" },
    { name: "/check_code", description: "Check verification code status or validate license", category: "Verification" },
    { name: "/setup", description: "Configure bot settings for your server", category: "Setup" },
    { name: "/setorg", description: "Set default Star Citizen organization", category: "Setup" },
    { name: "/setrole", description: "Set verified member role", category: "Setup" },
    { name: "/setlogchannel", description: "Set verification log channel", category: "Setup" },
    { name: "/setupdateschannel", description: "Set Star Citizen status updates channel", category: "Setup" },
    { name: "/verification_panel", description: "Create interactive verification panel", category: "Setup" },
    { name: "/listverified", description: "List all verified members", category: "Management" },
    { name: "/unverify", description: "Remove verification from a member", category: "Management" },
    { name: "/wipe_verifications", description: "Clear all verifications (Admin only)", category: "Management" },
    { name: "/scstatus", description: "Check current Star Citizen server status", category: "Status" },
    { name: "/botstatus", description: "View detailed bot status and statistics", category: "Status" },
    { name: "/generate_license", description: "Generate new license code (Bot Manager)", category: "Licensing" },
    { name: "/check_server_license", description: "Check server license status", category: "Licensing" },
    { name: "/list_licenses", description: "List all license codes (Bot Manager)", category: "Licensing" },
    { name: "/revoke_license", description: "Revoke a license code (Bot Manager)", category: "Licensing" },
    { name: "/monetization_stats", description: "View purchase and license statistics", category: "Licensing" },
    { name: "/add_bot_manager", description: "Add bot manager (Current Manager)", category: "Administration" },
    { name: "/remove_bot_manager", description: "Remove bot manager (Current Manager)", category: "Administration" },
    { name: "/list_bot_managers", description: "List all bot managers", category: "Administration" },
    { name: "/restart_bot", description: "Restart the bot (Bot Manager)", category: "Administration" },
    { name: "/force_sync", description: "Force sync slash commands (Bot Manager)", category: "Administration" },
    { name: "/help", description: "Show comprehensive help information", category: "General" },
    { name: "/botinfo", description: "Display bot information and statistics", category: "General" }
  ]
};

// Routes
app.get('/', (req, res) => {
  res.render('index', { config: BOT_CONFIG });
});

app.get('/commands', (req, res) => {
  res.render('commands', { config: BOT_CONFIG });
});

app.get('/features', (req, res) => {
  res.render('features', { config: BOT_CONFIG });
});

app.get('/status', (req, res) => {
  res.render('status', { config: BOT_CONFIG });
});

app.get('/invite', (req, res) => {
  res.redirect(BOT_CONFIG.invite_url);
});

// API endpoint for bot stats (if needed)
app.get('/api/stats', (req, res) => {
  res.json({
    guilds: 130,
    features: BOT_CONFIG.features.length,
    commands: BOT_CONFIG.all_commands.length,
    uptime: "99.9%"
  });
});

// Real-time status API endpoints
app.get('/api/status', async (req, res) => {
  try {
    // This would connect to your actual bot's status
    const status = {
      bot: {
        status: "operational",
        uptime: "99.9%",
        guilds: 130,
        response_time: 142,
        last_restart: new Date(Date.now() - 24 * 60 * 60 * 1000).toISOString()
      },
      star_citizen: {
        status: "operational",
        pu_status: "operational",
        ptu_status: "operational",
        website_status: "operational",
        response_time: 89
      },
      database: {
        status: "operational",
        response_time: 23,
        connections: 12
      },
      discord_api: {
        status: "operational", 
        response_time: 156
      }
    };
    
    res.json(status);
  } catch (error) {
    res.status(500).json({ error: 'Failed to fetch status' });
  }
});

app.get('/api/status/history', (req, res) => {
  // Mock 24h history data - in production this would come from monitoring database
  const history = [];
  const now = Date.now();
  
  for (let i = 24; i >= 0; i--) {
    const timestamp = new Date(now - (i * 60 * 60 * 1000));
    history.push({
      timestamp: timestamp.toISOString(),
      bot_uptime: Math.random() > 0.01 ? 100 : 0,
      star_citizen_api: Math.random() > 0.05 ? 100 : 0,
      discord_api: Math.random() > 0.02 ? 100 : 0,
      database: Math.random() > 0.01 ? 100 : 0
    });
  }
  
  res.json(history);
});

app.listen(PORT, '0.0.0.0', () => {
  console.log(`Star Citizen Bot website running on port ${PORT}`);
  console.log(`Website accessible at: https://starcitizen-draw08467.replit.app`);
});