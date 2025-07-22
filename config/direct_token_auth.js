const { Authflow, Titles } = require('prismarine-auth');

async function getDirectToken() {
    try {
        console.log('Attempting to retrieve Microsoft token...');
        
        // Use a simpler identifier
        const authflow = new Authflow('realm_token', './minecraft_auth_cache', {
            flow: 'msal',
            authTitle: Titles.MinecraftJava
        });
        
        // Try to get cached token first
        try {
            const token = await authflow.getMinecraftJavaToken({ fetchEntitlements: false });
            
            console.log('\n🎉 SUCCESS! Microsoft API Token Retrieved:');
            console.log('='.repeat(60));
            console.log(token.access_token);
            console.log('='.repeat(60));
            
            console.log('\nProfile Information:');
            console.log('Username:', token.profile?.name || 'Not available');
            console.log('UUID:', token.profile?.id || 'Not available');
            
            console.log('\n📋 How to use this token:');
            console.log('1. Copy the token above');
            console.log('2. Use /setup-minecraft-automation in Discord');
            console.log('3. Choose "API Integration" method');
            console.log('4. Paste this token in the api_token field');
            
            return token.access_token;
            
        } catch (cacheError) {
            console.log('No cached token found, starting new authentication...');
            throw cacheError;
        }
        
    } catch (error) {
        console.error('Token retrieval failed:', error.message);
        
        console.log('\n🔄 Alternative Authentication Required');
        console.log('The system needs fresh authentication.');
        console.log('Please complete the browser authentication when prompted.');
        
        // Try interactive auth as fallback
        return await performInteractiveAuth();
    }
}

async function performInteractiveAuth() {
    try {
        const authflow = new Authflow('realm_token_interactive', './minecraft_auth_cache');
        const token = await authflow.getMinecraftJavaToken();
        
        console.log('\n🎉 Interactive Authentication Successful!');
        console.log('='.repeat(60));
        console.log('API Token:', token.access_token);
        console.log('='.repeat(60));
        
        return token.access_token;
        
    } catch (error) {
        console.error('Interactive authentication failed:', error.message);
        
        console.log('\n💡 Recommendation: Use Realm Invite Link Method');
        console.log('The API method requires complex authentication.');
        console.log('Consider using the simpler "Realm Invite Link" option instead.');
        
        return null;
    }
}

// Run the token retrieval
getDirectToken().then(token => {
    if (token) {
        console.log('\n✅ Token retrieved successfully!');
        process.exit(0);
    } else {
        console.log('\n❌ Token retrieval failed');
        process.exit(1);
    }
}).catch(error => {
    console.error('Fatal error:', error.message);
    process.exit(1);
});