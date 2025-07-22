const { RealmAPI } = require('prismarine-realms');
const { Authflow } = require('prismarine-auth');

async function debugRealmAPI() {
    try {
        console.log('🔧 Debug: Starting realm API test...');
        
        // Check if auth cache exists
        const fs = require('fs');
        const cacheFiles = fs.readdirSync('./minecraft_auth_cache');
        console.log('🔧 Debug: Cache files found:', cacheFiles);
        
        // Use the existing auth cache
        console.log('🔧 Debug: Creating Authflow with 3fa912...');
        const authflow = new Authflow('3fa912', './minecraft_auth_cache');
        
        console.log('🔧 Debug: Creating RealmAPI...');
        const api = RealmAPI.from(authflow, 'java');
        
        console.log('🔧 Debug: Testing realm invitation...');
        console.log('🔧 Debug: Target realm ID: 14805006');
        console.log('🔧 Debug: Target player: TestPlayer');
        
        // Add timeout to prevent hanging
        const timeoutPromise = new Promise((_, reject) =>
            setTimeout(() => reject(new Error('Operation timed out after 25 seconds')), 25000)
        );
        
        const invitePromise = api.invitePlayer(14805006, 'TestPlayer');
        
        await Promise.race([invitePromise, timeoutPromise]);
        
        console.log('🎉 SUCCESS: Player invited successfully');
        console.log(JSON.stringify({ success: true, message: 'Player invited successfully' }));
        
    } catch (error) {
        console.error('❌ ERROR:', error.message);
        console.error('🔧 Debug: Full error:', error);
        console.log(JSON.stringify({ success: false, message: error.message }));
    }
}

debugRealmAPI();