#!/usr/bin/env node
/**
 * Minecraft Realm Automation CLI
 * Command-line interface for the automation system
 */

const MinecraftRealmAutomation = require('./utils/minecraft_realm_automation.js');
const fs = require('fs');
const path = require('path');

async function main() {
    const args = process.argv.slice(2);
    
    if (args.length === 0) {
        console.log('Usage: node minecraft_realm_automation_cli.js <command> [options]');
        console.log('Commands:');
        console.log('  --setup-auth <email>              Setup Microsoft authentication');
        console.log('  --invite-player <username>        Invite a single player');
        console.log('  --process-discord <guild_id>      Process Discord approved invitations');
        console.log('  --list-realms                     List all available realms');
        console.log('  --set-realm <name>                Set current realm');
        console.log('  --list-players                    List current realm players');
        process.exit(1);
    }

    const automation = new MinecraftRealmAutomation();
    
    try {
        // Parse command line arguments
        const command = args[0];
        
        switch (command) {
            case '--setup-auth':
                if (args.length < 2) {
                    console.error('Error: Microsoft email required');
                    process.exit(1);
                }
                
                const email = args[1];
                console.log(`Setting up authentication for: ${email}`);
                
                const authResult = await automation.initialize({ username: email });
                console.log(JSON.stringify(authResult));
                break;
                
            case '--invite-player':
                if (args.length < 2) {
                    console.error('Error: Minecraft username required');
                    process.exit(1);
                }
                
                const username = args[1];
                const realmName = args[3] || 'CASA CARTEL'; // Default realm name
                
                // Initialize with stored credentials
                await automation.initialize({ username: 'stored' });
                await automation.setCurrentRealm(realmName);
                
                const inviteResult = await automation.invitePlayer(username);
                console.log(JSON.stringify(inviteResult));
                break;
                
            case '--process-discord':
                if (args.length < 2) {
                    console.error('Error: Guild ID required');
                    process.exit(1);
                }
                
                const guildId = parseInt(args[1]);
                const realmName2 = args[3] || 'CASA CARTEL';
                
                // Initialize and process Discord invitations
                await automation.initialize({ username: 'stored' });
                await automation.setCurrentRealm(realmName2);
                
                const results = await automation.processPendingDiscordInvitations(guildId);
                console.log(JSON.stringify({ success: true, results }));
                break;
                
            case '--list-realms':
                await automation.initialize({ username: 'stored' });
                const realms = await automation.getRealms();
                console.log(JSON.stringify({ success: true, realms: realms.map(r => ({ name: r.name, id: r.id, owner: r.owner })) }));
                break;
                
            case '--set-realm':
                if (args.length < 2) {
                    console.error('Error: Realm name required');
                    process.exit(1);
                }
                
                const targetRealm = args[1];
                await automation.initialize({ username: 'stored' });
                await automation.setCurrentRealm(targetRealm);
                
                console.log(JSON.stringify({ success: true, message: `Set current realm to: ${targetRealm}` }));
                break;
                
            case '--list-players':
                const realmName3 = args[1] || 'CASA CARTEL';
                await automation.initialize({ username: 'stored' });
                await automation.setCurrentRealm(realmName3);
                
                const players = await automation.getCurrentRealmPlayers();
                console.log(JSON.stringify({ success: true, players }));
                break;
                
            default:
                console.error(`Unknown command: ${command}`);
                process.exit(1);
        }
        
    } catch (error) {
        console.log(JSON.stringify({ 
            success: false, 
            message: error.message,
            error: error.toString()
        }));
        process.exit(1);
    }
}

main().catch(error => {
    console.log(JSON.stringify({ 
        success: false, 
        message: 'CLI execution failed',
        error: error.toString()
    }));
    process.exit(1);
});