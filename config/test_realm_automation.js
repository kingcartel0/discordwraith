#!/usr/bin/env node
/**
 * Test Minecraft Realm Automation using prismarine-realms
 */

const { Authflow } = require('prismarine-auth');
const { RealmAPI } = require('prismarine-realms');

async function testRealmAutomation() {
    try {
        console.log('🔐 Starting Minecraft Realm automation test...');
        
        // Create auth flow using existing cache
        const userIdentifier = 'minecraft_realm_user';
        const cacheDir = './minecraft_auth_cache';
        
        const authflow = new Authflow(userIdentifier, cacheDir);
        
        console.log('🎮 Initializing Realms API for Java Edition...');
        const api = RealmAPI.from(authflow, 'java');
        
        console.log('📋 Getting realms list...');
        const realms = await api.getRealms();
        
        console.log(`✅ Found ${realms.length} realms:`);
        realms.forEach((realm, index) => {
            console.log(`  ${index + 1}. ${realm.name} (ID: ${realm.id}) - ${realm.state}`);
        });
        
        if (realms.length > 0) {
            const realm = realms[0]; // Use first realm
            console.log(`\n🎯 Testing with realm: ${realm.name} (ID: ${realm.id})`);
            
            // Test inviting a player
            const testUsername = 'kingcartel';
            console.log(`👤 Attempting to invite player: ${testUsername}`);
            
            try {
                await api.invitePlayer(realm.id, testUsername);
                console.log(`✅ Successfully invited ${testUsername} to realm ${realm.name}`);
                return { success: true, message: `Successfully invited ${testUsername}` };
            } catch (inviteError) {
                console.log(`❌ Failed to invite ${testUsername}: ${inviteError.message}`);
                return { success: false, message: `Failed to invite: ${inviteError.message}` };
            }
        } else {
            console.log('❌ No realms found for this account');
            return { success: false, message: 'No realms found' };
        }
        
    } catch (error) {
        console.error('❌ Realm automation test failed:', error.message);
        return { success: false, message: `Test failed: ${error.message}` };
    }
}

// Run the test
testRealmAutomation().then(result => {
    console.log('\n=== Test Result ===');
    console.log(`Status: ${result.success ? 'SUCCESS' : 'FAILED'}`);
    console.log(`Message: ${result.message}`);
    process.exit(result.success ? 0 : 1);
});