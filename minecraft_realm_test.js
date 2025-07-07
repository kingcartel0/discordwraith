#!/usr/bin/env node
/**
 * Test Minecraft Realm Authentication
 * Simple test to verify prismarine-realms works
 */

const { Authflow } = require('prismarine-auth');
const { RealmAPI } = require('prismarine-realms');

async function testMinecraftAuth() {
    console.log('🔐 Testing Minecraft authentication...');
    
    try {
        // Create auth flow - this will create a browser window for login
        console.log('Creating authentication flow...');
        const authflow = new Authflow('test-user', './minecraft_auth_cache');
        
        // Initialize API
        console.log('Initializing Realms API...');
        const api = RealmAPI.from(authflow, 'java');
        
        // Test getting realms
        console.log('🎮 Fetching your realms...');
        const realms = await api.getRealms();
        
        console.log(`✅ Success! Found ${realms.length} realm(s):`);
        realms.forEach((realm, index) => {
            console.log(`  ${index + 1}. ${realm.name} (ID: ${realm.id})`);
            console.log(`     Owner: ${realm.owner}`);
            console.log(`     State: ${realm.state}`);
            console.log(`     Players: ${realm.players?.length || 0}/${realm.maxPlayers || 10}`);
        });
        
        return { success: true, realms };
        
    } catch (error) {
        console.error('❌ Authentication failed:', error.message);
        return { success: false, error: error.message };
    }
}

// Run the test
testMinecraftAuth().then(result => {
    console.log('\n=== TEST RESULT ===');
    console.log(JSON.stringify(result, null, 2));
}).catch(error => {
    console.error('Test failed:', error);
});