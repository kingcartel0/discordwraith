#!/usr/bin/env python3
"""
Test sticky message functionality by sending a message to trigger it
"""
import sqlite3
import os

def check_sticky_database():
    """Check sticky messages in database"""
    try:
        conn = sqlite3.connect("sticky_messages.db")
        cursor = conn.cursor()
        
        cursor.execute('SELECT channel_id, content, enabled, created_at FROM sticky_messages')
        results = cursor.fetchall()
        
        print("📌 Sticky Messages in Database:")
        if results:
            for channel_id, content, enabled, created_at in results:
                status = "✅ Enabled" if enabled else "❌ Disabled"
                print(f"  Channel {channel_id}: {status}")
                print(f"    Content: {content[:50]}...")
                print(f"    Created: {created_at}")
                print()
        else:
            print("  No sticky messages found")
        
        conn.close()
        return len(results)
        
    except Exception as e:
        print(f"❌ Database error: {e}")
        return 0

def check_ticket_database():
    """Check ticket panels in database"""
    try:
        conn = sqlite3.connect("ticket_system.db")
        cursor = conn.cursor()
        
        cursor.execute('SELECT guild_id, title, description, created_at FROM ticket_panels')
        results = cursor.fetchall()
        
        print("🎫 Ticket Panels in Database:")
        if results:
            for guild_id, title, description, created_at in results:
                print(f"  Guild {guild_id}: {title}")
                print(f"    Description: {description[:50]}...")
                print(f"    Created: {created_at}")
                print()
        else:
            print("  No ticket panels found")
        
        conn.close()
        return len(results)
        
    except Exception as e:
        print(f"❌ Database error: {e}")
        return 0

if __name__ == "__main__":
    print("=== TESTING DATABASE FUNCTIONALITY ===")
    sticky_count = check_sticky_database()
    ticket_count = check_ticket_database()
    
    print(f"Summary: {sticky_count} sticky messages, {ticket_count} ticket panels")