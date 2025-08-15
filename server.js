const express = require('express');
const { spawn } = require('child_process');
const path = require('path');
const app = express();
const port = process.env.PORT || 5000;

// Basic middleware
app.use(express.json());
app.use(express.static('public'));
app.use('/static', express.static('static'));

// Serve world maps with proper headers
app.use('/maps', express.static('public/maps', {
    setHeaders: (res, path) => {
        res.set('Cache-Control', 'public, max-age=60'); // Cache for 1 minute
        res.set('Access-Control-Allow-Origin', '*');
    }
}));

// Basic route
app.get('/', (req, res) => {
    res.send('Discord Bot Server Running');
});

// Health check
app.get('/health', (req, res) => {
    res.json({ status: 'OK', timestamp: new Date().toISOString() });
});

// World map endpoint
app.get('/api/world-map', (req, res) => {
    console.log('📍 World map requested');
    
    // Generate world map using Python script
    const python = spawn('python3', ['world_map_service.py'], {
        cwd: __dirname,
        stdio: ['pipe', 'pipe', 'pipe']
    });
    
    let mapData = Buffer.alloc(0);
    let errorData = '';
    
    python.stdout.on('data', (data) => {
        mapData = Buffer.concat([mapData, data]);
    });
    
    python.stderr.on('data', (data) => {
        errorData += data.toString();
    });
    
    python.on('close', (code) => {
        if (code === 0 && mapData.length > 0) {
            console.log(`✅ Generated world map: ${mapData.length} bytes`);
            res.setHeader('Content-Type', 'image/png');
            res.setHeader('Cache-Control', 'public, max-age=120'); // Cache for 2 minutes
            res.send(mapData);
        } else {
            console.error(`❌ World map generation failed: ${errorData}`);
            res.status(500).json({ error: 'Failed to generate world map' });
        }
    });
    
    python.on('error', (err) => {
        console.error(`❌ Python process error: ${err.message}`);
        res.status(500).json({ error: 'Internal server error' });
    });
});

// Star Citizen Tracker webhook endpoint - redirects to scrolls channel
app.post('/webhook/sc-tracker', (req, res) => {
    console.log('🚀 Star Citizen tracker webhook received - redirecting to scrolls channel');
    
    try {
        // Extract the webhook data
        const webhookData = req.body;
        
        // Check if we have embeds to process
        if (!webhookData.embeds || webhookData.embeds.length === 0) {
            console.log('❌ No embeds found in webhook data');
            return res.status(400).json({ error: 'No embeds found' });
        }
        
        const originalEmbed = webhookData.embeds[0];
        
        // Create modified embed with CARTEL branding
        const modifiedEmbed = {
            title: originalEmbed.title || 'Star Citizen Update',
            description: originalEmbed.description || '',
            color: 16711827, // Bright pink (#FF1493)
            author: {
                name: "Star Citizen Tracker - CARTEL",
                icon_url: "https://cdn.discordapp.com/icons/872042429472178208/a_5f2338cc84ed7c561359493d6b6d1234.gif",
                url: "https://discord.gg/cartel"
            },
            timestamp: new Date().toISOString(),
            footer: {
                text: "Star Citizen Updates • CARTEL PMC",
                icon_url: "https://cdn.discordapp.com/icons/872042429472178208/a_5f2338cc84ed7c561359493d6b6d1234.gif"
            }
        };
        
        // Add original URL if it exists (for clickable title)
        if (originalEmbed.url) {
            modifiedEmbed.url = originalEmbed.url;
        }
        
        // Add fields if they exist
        if (originalEmbed.fields) {
            modifiedEmbed.fields = originalEmbed.fields;
        }
        
        // Handle images: prioritize original image, use banner as large image only if no original
        if (originalEmbed.image) {
            modifiedEmbed.image = originalEmbed.image;
        } else {
            // Use our banner as large image only if no original image exists
            modifiedEmbed.image = {
                url: "https://i.ibb.co/k635DYBT/000bannersc.jpg"
            };
        }
        
        // Add original thumbnail if it exists
        if (originalEmbed.thumbnail) {
            modifiedEmbed.thumbnail = originalEmbed.thumbnail;
        }
        
        // Create the payload for the scrolls channel webhook
        const scrollsPayload = {
            username: "Star Citizen Tracker",
            avatar_url: "https://cdn.discordapp.com/icons/872042429472178208/a_5f2338cc84ed7c561359493d6b6d1234.gif",
            embeds: [modifiedEmbed]
        };
        
        // Forward to scrolls channel webhook
        const scrollsWebhookUrl = process.env.SCROLLS_WEBHOOK_URL;
        if (scrollsWebhookUrl) {
            fetch(scrollsWebhookUrl, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(scrollsPayload)
            })
            .then(response => {
                if (response.ok) {
                    console.log('✅ Successfully forwarded SC tracker update to scrolls channel');
                } else {
                    console.error(`❌ Failed to forward to scrolls channel: ${response.status}`);
                }
            })
            .catch(error => {
                console.error('❌ Error forwarding to scrolls channel:', error);
            });
        } else {
            console.log('⚠️ SCROLLS_WEBHOOK_URL not configured');
        }
        
        res.status(200).json({ success: true, message: 'SC tracker webhook processed' });
        
    } catch (error) {
        console.error('❌ Error processing SC tracker webhook:', error);
        res.status(500).json({ error: 'Processing failed' });
    }
});

app.listen(port, '0.0.0.0', () => {
    console.log(`Server running on port ${port}`);
});