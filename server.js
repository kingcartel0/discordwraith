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

app.listen(port, '0.0.0.0', () => {
    console.log(`Server running on port ${port}`);
});