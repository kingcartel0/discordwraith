
const { Authflow } = require('prismarine-auth');
const { RealmAPI } = require('prismarine-realms');
const fs = require('fs');

async function invitePlayer() {
    try {
        // Check for auth cache files
        const authCacheFiles = [
            './minecraft_auth_cache/3fa912_live-cache.json',
            './minecraft_auth_cache/3fa912_mca-cache.json', 
            './minecraft_auth_cache/3fa912_xbl-cache.json'
        ];
        
        const missingFiles = authCacheFiles.filter(file => !fs.existsSync(file));
        if (missingFiles.length > 0) {
            console.log(JSON.stringify({ 
                success: false, 
                message: 'Authentication cache files missing. Run /generate-microsoft-token to refresh authentication.' 
            }));
            return;
        }
        
        // Create authflow with timeout handling
        const authflow = new Authflow('3fa912', './minecraft_auth_cache');
        
        // Set shorter timeout for token validation
        const timeoutPromise = new Promise((_, reject) => {
            setTimeout(() => reject(new Error('Authentication timeout - tokens may be expired')), 15000);
        });
        
        // Try to create API with timeout
        const apiPromise = Promise.resolve(RealmAPI.from(authflow, 'java'));
        const api = await Promise.race([apiPromise, timeoutPromise]);
        
        // Invite player with timeout
        const invitePromise = api.invitePlayer(14805006, 'kingcartel');
        await Promise.race([invitePromise, new Promise((_, reject) => {
            setTimeout(() => reject(new Error('Invitation timeout')), 20000);
        })]);
        
        console.log(JSON.stringify({ success: true, message: 'Player invited successfully' }));
        
    } catch (error) {
        let errorMessage = error.message;
        
        // Detect authentication-related errors
        if (errorMessage.includes('authenticate') || errorMessage.includes('sign in') || 
            errorMessage.includes('First time signing in') || errorMessage.includes('expired')) {
            errorMessage = 'Microsoft authentication expired. Run /generate-microsoft-token to refresh authentication.';
        } else if (errorMessage.includes('timeout')) {
            errorMessage = 'Operation timed out. Authentication may be expired - run /generate-microsoft-token to refresh.';
        }
        
        console.log(JSON.stringify({ success: false, message: errorMessage }));
    }
}

invitePlayer();
