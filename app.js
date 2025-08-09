// Main entry point for deployment
const express = require('express');
const compression = require('compression');
const helmet = require('helmet');
const path = require('path');
const fetch = require('node-fetch'); // Import node-fetch

const app = express();

// Security and performance middleware
app.use(helmet({
  contentSecurityPolicy: {
    directives: {
      defaultSrc: ["'self'"],
      styleSrc: ["'self'", "'unsafe-inline'", "https://fonts.googleapis.com"],
      fontSrc: ["'self'", "https://fonts.gstatic.com"],
      scriptSrc: ["'self'", "'unsafe-inline'"],
      imgSrc: ["'self'", "data:", "https:"],
      connectSrc: ["'self'"]
    }
  }
}));

app.use(compression());
app.use(express.json());
app.use(express.urlencoded({ extended: true }));
app.use(express.static('public'));

// Set EJS as view engine
app.set('view engine', 'ejs');
app.set('views', path.join(__dirname, 'views'));

// Bot configuration
const config = {
  name: 'Star Citizen Verification Bot',
  description: 'The ultimate Discord bot for Star Citizen organizations with advanced verification, licensing, and status monitoring',
  invite_url: 'https://discord.com/api/oauth2/authorize?client_id=1340378958577680446&permissions=8&scope=bot%20applications.commands',
  support_server: 'https://discord.gg/your-support-server',
  features: [
    {
      title: 'RSI Profile Verification',
      description: 'Automatically verify Star Citizen players using their RSI handle and organization membership',
      commands: ['/verify', '/profile', '/unverify']
    },
    {
      title: 'Organization Management',
      description: 'Set up organization-specific verification with automatic role assignment and member tracking',
      commands: ['/setorg', '/setrole', '/listverified']
    },
    {
      title: 'Advanced Licensing',
      description: 'Premium licensing system with unique CARTEL-prefixed codes for exclusive server access',
      commands: ['/generate_license', '/check_server_license']
    },
    {
      title: 'Real-time Monitoring',
      description: 'Live status monitoring of Star Citizen services, APIs, and bot performance metrics',
      commands: ['/status', '/scstatus', '/botstatus']
    }
  ],
  commands: {
    categories: [
      {
        name: 'User Commands',
        description: 'Commands available to all server members',
        commands: [
          {
            name: 'verify',
            description: 'Verify your Star Citizen account using your RSI handle',
            parameters: [
              { name: 'rsi_handle', description: 'Your Star Citizen RSI handle', required: true }
            ],
            examples: ['CitizenHandle', 'MyRSIName'],
            permission: 'everyone'
          },
          {
            name: 'profile',
            description: 'View your or another player\'s Star Citizen profile information',
            parameters: [
              { name: 'user', description: 'Discord user to check (optional)', required: false }
            ],
            examples: ['@username', ''],
            permission: 'everyone'
          },
          {
            name: 'unverify',
            description: 'Remove your verification and associated roles',
            parameters: [],
            examples: [''],
            permission: 'everyone'
          }
        ]
      },
      {
        name: 'Server Setup',
        description: 'Commands for configuring the bot in your server',
        commands: [
          {
            name: 'setup',
            description: 'Interactive setup wizard for server configuration',
            parameters: [],
            examples: [''],
            permission: 'admin'
          },
          {
            name: 'setorg',
            description: 'Set the required Star Citizen organization for verification',
            parameters: [
              { name: 'organization', description: 'Organization name or SID', required: true }
            ],
            examples: ['CARTEL', 'TEST'],
            permission: 'admin'
          },
          {
            name: 'setrole',
            description: 'Set the role to assign to verified members',
            parameters: [
              { name: 'role', description: 'Discord role to assign', required: true }
            ],
            examples: ['@Verified', '@Member'],
            permission: 'admin'
          }
        ]
      }
    ]
  }
};

// Routes
app.get('/', (req, res) => {
  res.render('index', { config });
});

app.get('/features', (req, res) => {
  res.render('features', { config });
});

app.get('/commands', (req, res) => {
  res.render('commands', { config });
});

app.get('/status', (req, res) => {
  res.render('status', { config });
});

app.get('/invite', (req, res) => {
  res.redirect(config.invite_url);
});

// API Routes
app.get('/api/status', (req, res) => {
  const mockStatus = {
    bot: {
      status: 'operational',
      uptime: '99.9%',
      guilds: 129,
      response_time: 142,
      last_restart: new Date(Date.now() - 24 * 60 * 60 * 1000).toISOString()
    },
    star_citizen: {
      status: 'operational',
      pu_status: 'operational',
      ptu_status: 'operational',
      website_status: 'operational',
      response_time: 89
    },
    database: {
      status: 'operational',
      response_time: 23,
      connections: 12
    },
    discord_api: {
      status: 'operational',
      response_time: 156
    }
  };

  res.json(mockStatus);
});

app.get('/api/status/history', (req, res) => {
  const history = [];
  const now = Date.now();

  for (let i = 23; i >= 0; i--) {
    const time = new Date(now - i * 60 * 60 * 1000);
    history.push({
      timestamp: time.toISOString(),
      bot_uptime: Math.random() * 5 + 95,
      star_citizen_api: Math.random() * 10 + 90,
      discord_api: Math.random() * 8 + 92,
      database: Math.random() * 3 + 97
    });
  }

  res.json(history);
});

// Health check endpoint
app.get('/health', (req, res) => {
    res.json({ status: 'ok', message: 'Bot dashboard is running' });
});

// StarCitizen API proxy endpoint to flatten nested JSON
app.get('/api/sc-profile/:handle', async (req, res) => {
    try {
        const handle = req.params.handle;
        const apiKey = process.env.STARCITIZEN_API_KEY;

        if (!apiKey) {
            return res.status(500).json({ error: 'StarCitizen API key not configured' });
        }

        // Query the starcitizen-api.com
        const response = await fetch(`https://api.starcitizen-api.com/${apiKey}/v1/live/user/${handle}`, {
            headers: {
                'User-Agent': 'Replit-Proxy/1.0'
            }
        });

        if (!response.ok) {
            return res.status(response.status).json({ error: 'Failed to fetch from StarCitizen API' });
        }

        const data = await response.json();

        // Extract and flatten the data
        const flatData = {
            handle: data.data?.profile?.handle || handle,
            display: data.data?.profile?.display || data.data?.profile?.handle || handle,
            citizen_id: data.data?.profile?.id || null,
            enlisted: data.data?.profile?.enlisted || null,
            avatar: data.data?.profile?.image || null,
            organization: data.data?.organization?.name || null,
            org_sid: data.data?.organization?.sid || null,
            org_rank: data.data?.organization?.rank || null,
            verified: data.data?.profile?.verified || false,
            success: data.success === 1
        };

        res.json(flatData);

    } catch (error) {
        console.error('StarCitizen API proxy error:', error);
        res.status(500).json({ error: 'Internal server error' });
    }
});

// Error handling
app.use((req, res) => {
  res.status(404).render('index', { config });
});

app.use((err, req, res, next) => {
  console.error('Server error:', err);
  res.status(500).json({ error: 'Internal server error' });
});

const PORT = process.env.PORT || 5000;

app.listen(PORT, '0.0.0.0', () => {
  console.log(`Star Citizen Bot website running on port ${PORT}`);
  console.log(`Website accessible at deployment URL`);
});

module.exports = app;