import os
import psycopg2
from psycopg2.extras import RealDictCursor

def repair_lootbox_database():
    """Repair and standardize the lootbox database schema"""
    try:
        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()

        print("🔧 Starting lootbox database repair...")

        # First, check and fix lootbox_history table
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = 'lootbox_history'
            )
        """)

        history_table_exists = cursor.fetchone()[0]

        if history_table_exists:
            # Check if cost_paid column exists
            cursor.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.columns 
                    WHERE table_name = 'lootbox_history' 
                    AND column_name = 'cost_paid'
                    AND table_schema = 'public'
                )
            """)

            cost_paid_exists = cursor.fetchone()[0]

            if not cost_paid_exists:
                print("❌ Missing cost_paid column in lootbox_history. Adding...")
                cursor.execute("""
                    ALTER TABLE lootbox_history 
                    ADD COLUMN cost_paid DECIMAL(15,8) DEFAULT 0.0
                """)
                print("✅ Added cost_paid column to lootbox_history")
            else:
                print("✅ cost_paid column exists in lootbox_history")

            # Check if result_data column exists in lootbox_history
            cursor.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.columns 
                    WHERE table_name = 'lootbox_history' 
                    AND column_name = 'result_data'
                    AND table_schema = 'public'
                )
            """)

            result_data_exists = cursor.fetchone()[0]

            if not result_data_exists:
                print("❌ Missing result_data column in lootbox_history. Adding...")
                cursor.execute("""
                    ALTER TABLE lootbox_history 
                    ADD COLUMN result_data TEXT
                """)
                print("✅ Added result_data column to lootbox_history")
            else:
                print("✅ result_data column exists in lootbox_history")
        else:
            print("❌ lootbox_history table doesn't exist. Creating...")
            cursor.execute('''
                CREATE TABLE lootbox_history (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    lootbox_id INTEGER NOT NULL,
                    prize_id INTEGER,
                    opened_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    cost_paid DECIMAL(15,8) DEFAULT 0.0,
                    result_data TEXT,
                    FOREIGN KEY (lootbox_id) REFERENCES lootbox_configs (id) ON DELETE CASCADE,
                    FOREIGN KEY (prize_id) REFERENCES lootbox_prizes (id) ON DELETE SET NULL
                )
            ''')
            print("✅<bos>Created lootbox_history table with cost_paid column")

        # Check if lootbox_prizes table exists
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = 'lootbox_prizes'
            )
        """)

        result = cursor.fetchone()
        table_exists = result[0] if result and len(result) > 0 else False

        if not table_exists:
            print("❌ lootbox_prizes table doesn't exist. Creating...")
            cursor.execute('''
                CREATE TABLE lootbox_prizes (
                    id SERIAL PRIMARY KEY,
                    lootbox_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT,
                    rarity TEXT NOT NULL CHECK (rarity IN ('common', 'uncommon', 'rare', 'epic', 'legendary', 'mythic')),
                    prize_type TEXT NOT NULL,
                    prize_value TEXT,
                    custom_image_url TEXT,
                    artwork_path TEXT,
                    weight REAL DEFAULT 1.0,
                    enabled BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    card_border_color TEXT DEFAULT '#FFFFFF',
                    card_background_color TEXT DEFAULT '#1a1a1a',
                    prize_image_url TEXT,
                    animation_effect TEXT DEFAULT 'glow',
                    FOREIGN KEY (lootbox_id) REFERENCES lootbox_configs (id) ON DELETE CASCADE
                )
            ''')
            print("✅ Created lootbox_prizes table with correct schema")
        else:
            print("✅ lootbox_prizes table exists")

            # Check and add missing columns
            cursor.execute("""
                SELECT column_name FROM information_schema.columns 
                WHERE table_name = 'lootbox_prizes' AND table_schema = 'public'
            """)
            existing_columns = [row[0] for row in cursor.fetchall()]

            required_columns = {
                'lootbox_id': 'INTEGER',
                'name': 'TEXT',
                'description': 'TEXT', 
                'rarity': 'TEXT',
                'prize_type': 'TEXT',
                'prize_value': 'TEXT',
                'weight': 'REAL DEFAULT 1.0',
                'enabled': 'BOOLEAN DEFAULT TRUE',
                'card_border_color': 'TEXT DEFAULT \'#FFFFFF\'',
                'card_background_color': 'TEXT DEFAULT \'#1a1a1a\'',
                'prize_image_url': 'TEXT',
                'animation_effect': 'TEXT DEFAULT \'glow\'',
                'custom_image_url': 'TEXT',
                'artwork_path': 'TEXT'
            }

            for column_name, column_type in required_columns.items():
                if column_name not in existing_columns:
                    try:
                        cursor.execute(f'ALTER TABLE lootbox_prizes ADD COLUMN {column_name} {column_type}')
                        print(f"✅ Added missing column: {column_name}")
                    except Exception as e:
                        print(f"⚠️ Could not add column {column_name}: {e}")

        # Check lootbox_configs table
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = 'lootbox_configs'
            )
        """)

        result = cursor.fetchone()
        configs_exists = result[0] if result and len(result) > 0 else False

        if not configs_exists:
            print("❌ lootbox_configs table doesn't exist. Creating...")
            cursor.execute('''
                CREATE TABLE lootbox_configs (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT,
                    cost_currency TEXT DEFAULT 'currency',
                    cost_amount REAL DEFAULT 0.001,
                    max_daily_opens INTEGER DEFAULT 10,
                    enabled BOOLEAN DEFAULT TRUE,
                    custom_image_url TEXT,
                    animation_style TEXT DEFAULT 'horizontal_spin',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_by BIGINT NOT NULL,
                    UNIQUE(guild_id, name)
                )
            ''')
            print("✅ Created lootbox_configs table")
        else:
            print("✅ lootbox_configs table exists")

            # Check and add missing columns to lootbox_configs
            cursor.execute("""
                SELECT column_name FROM information_schema.columns 
                WHERE table_name = 'lootbox_configs' AND table_schema = 'public'
            """)
            existing_configs_columns = [row[0] for row in cursor.fetchall()]

            required_configs_columns = {
                'name': 'TEXT',
                'description': 'TEXT',
                'enabled': 'BOOLEAN DEFAULT TRUE',
                'custom_image_url': 'TEXT',
                'animation_style': 'TEXT DEFAULT \'horizontal_spin\'',
                'created_at': 'TIMESTAMP DEFAULT CURRENT_TIMESTAMP',
                'created_by': 'BIGINT',
                'cost_currency': 'TEXT DEFAULT \'currency\'',
                'cost_amount': 'REAL DEFAULT 0.001',
                'max_daily_opens': 'INTEGER DEFAULT 10'
            }

            for column_name, column_type in required_configs_columns.items():
                if column_name not in existing_configs_columns:
                    try:
                        cursor.execute(f'ALTER TABLE lootbox_configs ADD COLUMN {column_name} {column_type}')
                        print(f"✅ Added missing column to lootbox_configs: {column_name}")

                        # Special handling for name column - update null values
                        if column_name == 'name':
                            cursor.execute("""
                                UPDATE lootbox_configs 
                                SET name = 'Lootbox ' || id::text 
                                WHERE name IS NULL OR name = ''
                            """)
                            print("✅ Updated null name values with default names")

                            # Now add NOT NULL constraint
                            try:
                                cursor.execute('ALTER TABLE lootbox_configs ALTER COLUMN name SET NOT NULL')
                                print("✅ Added NOT NULL constraint to name column")
                            except Exception as constraint_error:
                                print(f"⚠️ Could not add NOT NULL constraint: {constraint_error}")

                    except Exception as e:
                        print(f"⚠️ Could not add column {column_name} to lootbox_configs: {e}")

        # Check and repair lootbox_daily_limits table
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = 'lootbox_daily_limits'
            )
        """)

        daily_limits_exists = cursor.fetchone()[0]

        if not daily_limits_exists:
            print("❌ lootbox_daily_limits table doesn't exist. Creating...")
            cursor.execute('''
                CREATE TABLE lootbox_daily_limits (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    lootbox_id INTEGER NOT NULL,
                    opens_today INTEGER DEFAULT 0,
                    last_reset_date DATE DEFAULT CURRENT_DATE,
                    UNIQUE(user_id, guild_id, lootbox_id),
                    FOREIGN KEY (lootbox_id) REFERENCES lootbox_configs (id) ON DELETE CASCADE
                )
            ''')
            print("✅ Created lootbox_daily_limits table")
        else:
            print("✅ lootbox_daily_limits table exists")

            # Check if lootbox_id column exists
            cursor.execute("""
                SELECT column_name FROM information_schema.columns 
                WHERE table_name = 'lootbox_daily_limits' AND table_schema = 'public'
                AND column_name = 'lootbox_id'
            """)

            lootbox_id_exists = cursor.fetchone()

            if not lootbox_id_exists:
                print("❌ lootbox_id column missing from lootbox_daily_limits. Adding...")
                try:
                    cursor.execute('ALTER TABLE lootbox_daily_limits ADD COLUMN lootbox_id INTEGER NOT NULL DEFAULT 1')
                    cursor.execute('ALTER TABLE lootbox_daily_limits ADD CONSTRAINT fk_lootbox_daily_limits_lootbox_id FOREIGN KEY (lootbox_id) REFERENCES lootbox_configs (id) ON DELETE CASCADE')
                    print("✅ Added lootbox_id column to lootbox_daily_limits")
                except Exception as e:
                    print(f"⚠️ Could not add lootbox_id column: {e}")
            else:
                print("✅ lootbox_id column exists in lootbox_daily_limits")

            # Check and add unique constraint if missing
            cursor.execute("""
                SELECT constraint_name FROM information_schema.table_constraints 
                WHERE table_name = 'lootbox_daily_limits' AND table_schema = 'public' 
                AND constraint_type = 'UNIQUE'
                AND constraint_name LIKE '%user_id%'
            """)

            unique_constraint_exists = cursor.fetchone()

            if not unique_constraint_exists:
                print("❌ Unique constraint missing from lootbox_daily_limits. Adding...")
                try:
                    # Drop existing constraint if it exists with a different name
                    cursor.execute("""
                        SELECT constraint_name FROM information_schema.table_constraints 
                        WHERE table_name = 'lootbox_daily_limits' AND table_schema = 'public' 
                        AND constraint_type = 'UNIQUE'
                    """)
                    existing_constraints = cursor.fetchall()
                    for constraint in existing_constraints:
                        cursor.execute(f'ALTER TABLE lootbox_daily_limits DROP CONSTRAINT IF EXISTS {constraint[0]}')

                    # Add the correct unique constraint
                    cursor.execute('ALTER TABLE lootbox_daily_limits ADD CONSTRAINT lootbox_daily_limits_unique UNIQUE (user_id, guild_id, lootbox_id)')
                    print("✅ Added unique constraint to lootbox_daily_limits")
                except Exception as e:
                    print(f"⚠️ Could not add unique constraint: {e}")
            else:
                print("✅ Unique constraint exists in lootbox_daily_limits")

        # Check and repair lootbox_history table
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = 'lootbox_history'
            )
        """)

        history_exists = cursor.fetchone()[0]

        if not history_exists:
            print("❌ lootbox_history table doesn't exist. Creating...")
            cursor.execute('''
                CREATE TABLE lootbox_history (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    lootbox_id INTEGER NOT NULL,
                    prize_id INTEGER,
                    opened_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    cost_paid REAL,
                    result_data TEXT,
                    FOREIGN KEY (lootbox_id) REFERENCES lootbox_configs (id) ON DELETE CASCADE,
                    FOREIGN KEY (prize_id) REFERENCES lootbox_prizes (id) ON DELETE SET NULL
                )
            ''')
            print("✅ Created lootbox_history table")
        else:
            print("✅ lootbox_history table exists")

        conn.commit()
        conn.close()
        print("🎉 Database repair completed successfully!")
        return True

    except Exception as e:
        print(f"❌ Database repair failed: {e}")
        return False

if __name__ == "__main__":
    repair_lootbox_database()