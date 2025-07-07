#!/usr/bin/env node
/**
 * Minecraft Realm Automation System
 * Uses prismarine-realms to automatically invite players to realms
 */

const { Authflow } = require('prismarine-auth');
const { RealmAPI } = require('prismarine-realms');
const fs = require('fs');
const path = require('path');

class MinecraftRealmAutomation {
    constructor() {
        this.authflow = null;
        this.api = null;
        this.authenticated = false;
        this.currentRealm = null;
    }

    /**
     * Initialize authentication with Microsoft account
     */
    async initialize(microsoftCredentials) {
        try {
            console.log('🔐 Initializing Microsoft authentication...');
            
            // Create auth flow
            this.authflow = new Authflow(microsoftCredentials.username, './minecraft_auth_cache');
            
            // Initialize Realms API for Java Edition
            this.api = RealmAPI.from(this.authflow, 'java');
            
            this.authenticated = true;
            console.log('✅ Authentication successful');
            
            return { success: true, message: 'Authentication initialized successfully' };
        } catch (error) {
            console.error('❌ Authentication failed:', error.message);
            return { success: false, message: `Authentication failed: ${error.message}` };
        }
    }

    /**
     * Get all realms for the authenticated user
     */
    async getRealms() {
        if (!this.authenticated) {
            throw new Error('Not authenticated. Call initialize() first.');
        }

        try {
            console.log('📋 Fetching user realms...');
            const realms = await this.api.getRealms();
            
            console.log(`Found ${realms.length} realm(s):`);
            realms.forEach((realm, index) => {
                console.log(`  ${index + 1}. ${realm.name} (ID: ${realm.id})`);
                console.log(`     Owner: ${realm.owner}`);
                console.log(`     State: ${realm.state}`);
                console.log(`     Players: ${realm.players?.length || 0}/${realm.maxPlayers || 10}`);
            });

            return realms;
        } catch (error) {
            console.error('❌ Failed to fetch realms:', error.message);
            throw error;
        }
    }

    /**
     * Set the current realm to work with
     */
    async setCurrentRealm(realmName) {
        const realms = await this.getRealms();
        this.currentRealm = realms.find(realm => realm.name === realmName);
        
        if (!this.currentRealm) {
            throw new Error(`Realm "${realmName}" not found`);
        }

        console.log(`🎮 Set current realm: ${this.currentRealm.name}`);
        return this.currentRealm;
    }

    /**
     * Get player UUID from Minecraft username
     */
    async getPlayerUUID(username) {
        try {
            const response = await fetch(`https://api.mojang.com/users/profiles/minecraft/${username}`);
            
            if (!response.ok) {
                throw new Error(`Player "${username}" not found`);
            }

            const data = await response.json();
            return data.id; // UUID without hyphens
        } catch (error) {
            console.error(`❌ Failed to get UUID for ${username}:`, error.message);
            throw error;
        }
    }

    /**
     * Invite a player to the current realm
     */
    async invitePlayer(username) {
        if (!this.currentRealm) {
            throw new Error('No realm selected. Call setCurrentRealm() first.');
        }

        try {
            console.log(`🎯 Inviting player: ${username}`);
            
            // Get player UUID
            const uuid = await this.getPlayerUUID(username);
            console.log(`   UUID: ${uuid}`);

            // Ensure realm is open
            await this.currentRealm.open();
            console.log(`   Realm opened for invitations`);

            // Invite the player
            await this.currentRealm.invitePlayer(uuid, username);
            
            console.log(`✅ Successfully invited ${username} to ${this.currentRealm.name}`);
            return { success: true, message: `Player ${username} invited successfully` };
            
        } catch (error) {
            console.error(`❌ Failed to invite ${username}:`, error.message);
            return { success: false, message: `Failed to invite ${username}: ${error.message}` };
        }
    }

    /**
     * Invite multiple players in batch
     */
    async invitePlayersInBatch(usernames) {
        if (!this.currentRealm) {
            throw new Error('No realm selected. Call setCurrentRealm() first.');
        }

        const results = [];
        
        console.log(`📨 Starting batch invitation for ${usernames.length} player(s)...`);

        for (const username of usernames) {
            const result = await this.invitePlayer(username);
            results.push({ username, ...result });
            
            // Add delay between invitations to avoid rate limiting
            await new Promise(resolve => setTimeout(resolve, 2000));
        }

        const successful = results.filter(r => r.success).length;
        const failed = results.filter(r => !r.success).length;
        
        console.log(`📊 Batch invitation complete: ${successful} successful, ${failed} failed`);
        return results;
    }

    /**
     * Get current realm players
     */
    async getCurrentRealmPlayers() {
        if (!this.currentRealm) {
            throw new Error('No realm selected. Call setCurrentRealm() first.');
        }

        try {
            // Refresh realm data
            const updatedRealm = await this.api.getRealm(this.currentRealm.id);
            this.currentRealm = updatedRealm;

            console.log(`👥 Current players in ${this.currentRealm.name}:`);
            
            if (this.currentRealm.players && this.currentRealm.players.length > 0) {
                this.currentRealm.players.forEach((player, index) => {
                    console.log(`  ${index + 1}. ${player.name} (${player.uuid})`);
                    console.log(`     Permission: ${player.permission}`);
                    console.log(`     Online: ${player.online ? 'Yes' : 'No'}`);
                });
            } else {
                console.log('  No players currently in the realm');
            }

            return this.currentRealm.players || [];
        } catch (error) {
            console.error('❌ Failed to get realm players:', error.message);
            throw error;
        }
    }

    /**
     * Get realm address for direct connection
     */
    async getRealmAddress() {
        if (!this.currentRealm) {
            throw new Error('No realm selected. Call setCurrentRealm() first.');
        }

        try {
            const address = await this.currentRealm.getAddress();
            console.log(`🌐 Realm address: ${address.address}:${address.port}`);
            return address;
        } catch (error) {
            console.error('❌ Failed to get realm address:', error.message);
            throw error;
        }
    }

    /**
     * Process pending invitations from Discord database
     */
    async processPendingDiscordInvitations(guildId) {
        const sqlite3 = require('sqlite3').verbose();
        const db = new sqlite3.Database('./minecraft_realm.db');

        return new Promise((resolve, reject) => {
            db.all(
                'SELECT * FROM realm_invitations WHERE guild_id = ? AND status = "approved"',
                [guildId],
                async (err, rows) => {
                    if (err) {
                        reject(err);
                        return;
                    }

                    if (rows.length === 0) {
                        console.log('📭 No approved invitations to process');
                        resolve([]);
                        return;
                    }

                    console.log(`📮 Processing ${rows.length} approved invitation(s)...`);
                    
                    const results = [];
                    
                    for (const row of rows) {
                        const { id, minecraft_username, discord_user_id } = row;
                        
                        try {
                            const inviteResult = await this.invitePlayer(minecraft_username);
                            
                            if (inviteResult.success) {
                                // Update database to mark as invited
                                db.run(
                                    'UPDATE realm_invitations SET status = "invited", processed_at = CURRENT_TIMESTAMP WHERE id = ?',
                                    [id]
                                );
                                
                                // Add to realm members table
                                db.run(`
                                    INSERT OR REPLACE INTO realm_members 
                                    (guild_id, discord_user_id, minecraft_username, status, invited_at)
                                    VALUES (?, ?, ?, 'invited', CURRENT_TIMESTAMP)
                                `, [guildId, discord_user_id, minecraft_username]);
                            }
                            
                            results.push({
                                id,
                                minecraft_username,
                                discord_user_id,
                                ...inviteResult
                            });
                            
                        } catch (error) {
                            console.error(`Failed to process invitation for ${minecraft_username}:`, error.message);
                            results.push({
                                id,
                                minecraft_username,
                                discord_user_id,
                                success: false,
                                message: error.message
                            });
                        }
                    }
                    
                    resolve(results);
                }
            );
        });
    }
}

// Export for use in other modules
module.exports = MinecraftRealmAutomation;

// CLI usage
if (require.main === module) {
    const automation = new MinecraftRealmAutomation();
    
    // Example usage
    async function example() {
        try {
            // Initialize with Microsoft credentials (you'll need to provide these)
            await automation.initialize({
                username: 'your_minecraft_email@example.com'
                // The library will handle the authentication flow
            });
            
            // Get all realms
            await automation.getRealms();
            
            // Set current realm
            await automation.setCurrentRealm('CASA CARTEL');
            
            // Process Discord approved invitations
            const results = await automation.processPendingDiscordInvitations(872042429472178208);
            console.log('Automation results:', results);
            
        } catch (error) {
            console.error('Automation error:', error.message);
        }
    }
    
    // Uncomment to run example
    // example();
}