const { Authflow, Titles } = require('prismarine-auth')

async function getMicrosoftToken() {
    try {
        console.log('Starting Microsoft authentication for Minecraft Realms with proper scopes...')
        
        // Create auth flow for Minecraft with Realms-specific configuration
        const userIdentifier = 'minecraft_realm_admin'
        const cacheDir = './minecraft_auth_cache'
        
        // Configure authflow with specific options for Realms access
        const authflow = new Authflow(userIdentifier, cacheDir, {
            authTitle: Titles.MinecraftJava,
            deviceType: 'Win32',
            flow: 'live'
        })
        
        // Clear any existing cache to force fresh authentication
        try {
            await authflow.reset()
            console.log('Cleared previous authentication cache')
        } catch (e) {
            console.log('No previous cache to clear')
        }
        
        // Get Minecraft access token with proper Realms permissions
        console.log('Authenticating with Microsoft Account...')
        const mcData = await authflow.getMinecraftJavaToken()
        console.log('✅ Successfully authenticated with Microsoft!')
        
        // Extract profile info from the pfd (profile data) array
        const minecraftProfile = mcData.pfd?.find(p => p.type === 'mc')
        console.log('Minecraft Profile:', minecraftProfile?.name || 'Unknown')
        console.log('UUID:', minecraftProfile?.id || 'Unknown')
        
        // Get Xbox Live token (required for Realms API access)
        const xblData = await authflow.getXboxToken()
        console.log('Xbox Live authenticated with Realms permissions')
        
        // The access token you need for API calls
        const accessToken = mcData.token  // Fixed: token field, not access_token
        
        // Debug the mcData structure
        console.log('\n--- Debug Info ---')
        console.log('mcData keys:', Object.keys(mcData))
        console.log('Profile available:', !!mcData.profile)
        console.log('Access token available:', !!accessToken)
        console.log('Profile name:', minecraftProfile?.name || 'Not found')
        
        if (!accessToken) {
            console.log('❌ Access token is undefined!')
            console.log('Full mcData:', JSON.stringify(mcData, null, 2))
            return null
        }
        
        console.log('\n=== API TOKEN FOR DISCORD BOT ===')
        console.log('Copy this token and use it in the /setup-minecraft-automation command:')
        console.log(accessToken)
        console.log('=====================================\n')
        
        // Also show the bearer token format
        console.log('Bearer token format for direct API calls:')
        console.log(`Bearer ${accessToken}`)
        
        console.log('\n📋 How to use this token:')
        console.log('1. Copy the token above')
        console.log('2. Go to your Discord server')
        console.log('3. Use the command: /setup-minecraft-automation')
        console.log('4. Choose "API Integration" method')
        console.log('5. Paste the token in the api_token field')
        console.log('')
        console.log('⚠️  IMPORTANT: Make sure your Microsoft account:')
        console.log('   • Owns or has admin access to the Minecraft Realm')
        console.log('   • Has an active Minecraft Java Edition license')
        console.log('   • Has Realms subscription or permissions')
        console.log('')
        console.log('📖 If you get 403/404 errors, your account may not own the realm.')
        console.log('   In that case, the system will automatically switch to manual instructions.')
        
        return accessToken
        
    } catch (error) {
        console.error('❌ Authentication failed:', error.message)
        console.log('\n🔧 Troubleshooting steps:')
        console.log('1. Make sure you have a valid Microsoft account')
        console.log('2. Your account must own Minecraft Java Edition')
        console.log('3. You must be the owner of the Minecraft Realm')
        console.log('4. Try clearing the cache: rm -rf minecraft_auth_cache')
        console.log('5. Make sure you can log into Minecraft normally')
        console.log('\n💡 Alternative: Use the "Realm Invite Link" method instead')
        console.log('   This is easier and works just as well for most users.')
    }
}

// Run the authentication
getMicrosoftToken()