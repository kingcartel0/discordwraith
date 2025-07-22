const { RealmAPI } = require('prismarine-realms');
const { Authflow } = require('prismarine-auth');
const fs = require('fs');

async function testRealmInvite() {
    try {
        console.log('🔧 Starting direct realm invitation test...');
        
        // Check cache files
        const cacheFiles = fs.readdirSync('./minecraft_auth_cache');
        console.log('🔧 Cache files found:', cacheFiles.length);
        
        // Try to load existing auth cache first
        const authflow = new Authflow('3fa912', './minecraft_auth_cache');
        
        // Check if we have valid tokens
        const liveCache = './minecraft_auth_cache/3fa912_live-cache.json';
        const mcaCache = './minecraft_auth_cache/3fa912_mca-cache.json';
        const xblCache = './minecraft_auth_cache/3fa912_xbl-cache.json';
        
        if (fs.existsSync(liveCache) && fs.existsSync(mcaCache) && fs.existsSync(xblCache)) {
            console.log('🔧 Found existing auth cache files');
            
            // Create RealmAPI with existing auth
            const api = RealmAPI.from(authflow, 'java');
            
            console.log('🔧 Attempting to invite TestPlayer to realm 14805006...');
            
            // Set a shorter timeout to avoid hanging
            const timeoutPromise = new Promise((_, reject) => {
                setTimeout(() => reject(new Error('Timeout: Operation took too long')), 15000);
            });
            
            const invitePromise = api.invitePlayer(14805006, 'TestPlayer');
            
            const result = await Promise.race([invitePromise, timeoutPromise]);
            
            console.log('🎉 SUCCESS: Invitation sent successfully');
            console.log('Result:', result);
            
            return { success: true, message: 'Player invited successfully' };
            
        } else {
            console.log('❌ Missing auth cache files');
            return { success: false, message: 'Authentication cache files not found' };
        }
        
    } catch (error) {
        console.error('❌ Error:', error.message);
        
        // Check if it's an authentication error
        if (error.message.includes('authenticate') || error.message.includes('sign in')) {
            console.log('❌ Authentication required - tokens may be expired');
            return { success: false, message: 'Authentication tokens expired, manual refresh required' };
        }
        
        return { success: false, message: error.message };
    }
}

// Run the test
testRealmInvite().then(result => {
    console.log('\n📋 Final Result:');
    console.log(JSON.stringify(result, null, 2));
    process.exit(result.success ? 0 : 1);
});