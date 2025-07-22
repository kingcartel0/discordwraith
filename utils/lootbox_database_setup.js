const sqlite3 = require('sqlite3').verbose();
const fs = require('fs');

/**
 * Initialize lootbox system database tables with exact visual specifications
 * Cards with prominent borders, radial colors based on rarity, same visual appearance
 */
function initializeLootboxDatabase() {
    console.log('🎰 INITIALIZING LOOTBOX DATABASE TABLES 🎰');
    
    const dbPath = './lootbox_system.db';
    const db = new sqlite3.Database(dbPath);
    
    db.serialize(() => {
        // Lootbox configurations table
        db.run(`
            CREATE TABLE IF NOT EXISTS lootbox_configs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id TEXT NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                cost_currency TEXT DEFAULT 'currency',
                cost_amount REAL DEFAULT 0.001,
                max_daily_opens INTEGER DEFAULT 10,
                enabled BOOLEAN DEFAULT 1,
                custom_image_url TEXT,
                animation_style TEXT DEFAULT 'horizontal_spin',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by TEXT NOT NULL,
                UNIQUE(guild_id, name)
            )
        `, (err) => {
            if (err) {
                console.error('Error creating lootbox_configs table:', err);
            } else {
                console.log('✅ lootbox_configs table ready');
            }
        });

        // Lootbox prizes table with visual specifications (fixed column names)
        db.run(`
            CREATE TABLE IF NOT EXISTS lootbox_prizes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lootbox_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                prize_value TEXT NOT NULL,
                rarity TEXT NOT NULL CHECK (rarity IN ('common', 'uncommon', 'rare', 'epic', 'legendary', 'mythic')),
                weight REAL NOT NULL DEFAULT 1.0,
                card_border_color TEXT DEFAULT '#FFFFFF',
                card_background_color TEXT DEFAULT '#1a1a1a',
                prize_image_url TEXT,
                animation_effect TEXT DEFAULT 'glow',
                enabled INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (lootbox_id) REFERENCES lootbox_configs(id) ON DELETE CASCADE
            )
        `, (err) => {
            if (err) {
                console.error('Error creating lootbox_prizes table:', err);
            } else {
                console.log('✅ lootbox_prizes table ready');
            }
        });

        // User lootbox history table
        db.run(`
            CREATE TABLE IF NOT EXISTS lootbox_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                guild_id TEXT NOT NULL,
                lootbox_id INTEGER NOT NULL,
                prize_id INTEGER NOT NULL,
                prize_name TEXT NOT NULL,
                prize_value REAL NOT NULL,
                rarity TEXT NOT NULL,
                opened_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                screenshot_path TEXT,
                animation_gif_path TEXT,
                FOREIGN KEY (lootbox_id) REFERENCES lootbox_configs(id),
                FOREIGN KEY (prize_id) REFERENCES lootbox_prizes(id)
            )
        `, (err) => {
            if (err) {
                console.error('Error creating lootbox_history table:', err);
            } else {
                console.log('✅ lootbox_history table ready');
            }
        });

        // User daily limits tracking
        db.run(`
            CREATE TABLE IF NOT EXISTS lootbox_daily_limits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                guild_id TEXT NOT NULL,
                lootbox_id INTEGER NOT NULL,
                opens_today INTEGER DEFAULT 0,
                last_reset_date TEXT NOT NULL,
                UNIQUE(user_id, guild_id, lootbox_id),
                FOREIGN KEY (lootbox_id) REFERENCES lootbox_configs(id)
            )
        `, (err) => {
            if (err) {
                console.error('Error creating lootbox_daily_limits table:', err);
            } else {
                console.log('✅ lootbox_daily_limits table ready');
            }
        });

        // Insert default CARTEL Elite Case with original visual theme
        db.run(`
            INSERT OR IGNORE INTO lootbox_configs 
            (guild_id, name, description, cost_currency, cost_amount, max_daily_opens, enabled, animation_style, created_by)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        `, [
            '872042429472178208', 
            'CARTEL Elite Case', 
            '🎰 Premium CARTEL gambling case with rare rewards', 
            'coins', 
            100, 
            10, 
            1, 
            'horizontal_spin',
            'system'
        ], function(err) {
            if (err) {
                console.error('Error inserting default lootbox config:', err);
            } else if (this.changes > 0) {
                console.log('✅ Default CARTEL Elite Case created');
                
                // Insert default prizes with exact visual specifications  
                const lootboxId = this.lastID;
                const defaultPrizes = [
                    {
                        name: 'Common Coin Bonus',
                        description: '+100 CARTEL Coins',
                        value: JSON.stringify({coins: 100}),
                        rarity: 'common', 
                        weight: 60.0,
                        border_color: '#8e8e8e',
                        bg_color: '#2a2a2a'
                    },
                    {
                        name: 'Medium Coin Bonus',
                        description: '+500 CARTEL Coins', 
                        value: JSON.stringify({coins: 500}),
                        rarity: 'uncommon',
                        weight: 25.0,
                        border_color: '#4CAF50',
                        bg_color: '#1a2a1a'
                    },
                    {
                        name: 'Large Coin Bonus',
                        description: '+1000 CARTEL Coins',
                        value: JSON.stringify({coins: 1000}), 
                        rarity: 'rare',
                        weight: 10.0,
                        border_color: '#1e90ff',
                        bg_color: '#1a2332'
                    },
                    {
                        name: 'VIP Role',
                        description: 'Exclusive VIP access',
                        value: JSON.stringify({role: 'VIP', coins: 2500}),
                        rarity: 'epic',
                        weight: 4.0,
                        border_color: '#9932cc',
                        bg_color: '#2a1a32'
                    },
                    {
                        name: 'Bitcoin Bonus',
                        description: '+0.01 BTC',
                        value: JSON.stringify({btc: 0.01, coins: 5000}),
                        rarity: 'legendary',
                        weight: 0.9,
                        border_color: '#ffa500',
                        bg_color: '#322a1a'
                    },
                    {
                        name: 'MEGA JACKPOT',
                        description: '+0.1 BTC + Special Role',
                        value: JSON.stringify({btc: 0.1, role: 'MEGA WINNER', coins: 10000}),
                        rarity: 'mythic',
                        weight: 0.1,
                        border_color: '#ff6347',
                        bg_color: '#321e1a'
                    }
                ];

                // Insert prizes with proper database handle management
                let prizesInserted = 0;
                const totalPrizes = defaultPrizes.length;
                
                defaultPrizes.forEach((prize, index) => {
                    db.run(`
                        INSERT OR IGNORE INTO lootbox_prizes 
                        (lootbox_id, name, description, prize_value, rarity, weight, card_border_color, card_background_color)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    `, [
                        lootboxId,
                        prize.name,
                        prize.description,
                        prize.value,
                        prize.rarity,
                        prize.weight,
                        prize.border_color,
                        prize.bg_color
                    ], (err) => {
                        prizesInserted++;
                        if (err) {
                            console.error(`Error inserting ${prize.name}:`, err);
                        } else {
                            console.log(`✅ ${prize.name} prize added`);
                        }
                        
                        // Close database after all inserts complete
                        if (prizesInserted === totalPrizes) {
                            console.log('🎰 ALL LOOTBOX PRIZES INITIALIZED 🎰');
                        }
                    });
                });
            }
        });
    });

    db.close((err) => {
        if (err) {
            console.error('Error closing lootbox database:', err);
        } else {
            console.log('🎰 LOOTBOX DATABASE INITIALIZATION COMPLETE 🎰');
        }
    });
}

module.exports = { initializeLootboxDatabase };