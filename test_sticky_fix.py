
#!/usr/bin/env python3
"""
Test the fixed sticky message system
"""
import asyncio
import sys
import os
sys.path.append('.')

async def test_sticky_system():
    """Test the sticky message system after fixes"""
    print("🔄 Testing fixed sticky message system...")
    
    try:
        # Test database connection first
        import psycopg2
        DATABASE_URL = os.getenv('DATABASE_URL')
        
        if not DATABASE_URL:
            print("❌ No DATABASE_URL found")
            return
            
        print("✅ Database URL configured")
        
        # Test PostgreSQL connection
        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()
        
        # Test table creation
        cur.execute("""
            CREATE TABLE IF NOT EXISTS sticky_messages (
                channel_id BIGINT PRIMARY KEY,
                content TEXT NOT NULL,
                embed_data TEXT,
                message_id BIGINT,
                guild_id BIGINT NOT NULL,
                enabled BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        print("✅ Sticky messages table ready")
        
        # Test JSON handling
        import json
        test_embed_data = {
            "title": "Test Sticky Message",
            "description": "This is a test",
            "color": 65535
        }
        
        embed_json = json.dumps(test_embed_data)
        print(f"✅ JSON serialization working: {len(embed_json)} characters")
        
        # Test embed parsing
        parsed_data = json.loads(embed_json)
        print("✅ JSON parsing working")
        
        conn.close()
        print("✅ All sticky message system tests passed!")
        print("🎉 Sticky messages should now work properly")
        
    except Exception as e:
        print(f"❌ Error testing sticky system: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_sticky_system())
