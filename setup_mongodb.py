
#!/usr/bin/env python3
"""
MongoDB setup script for Replit environment
"""

import os
import subprocess
import sys
import logging
from utils.mongodb_handler import mongodb_handler

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def install_mongodb():
    """Install MongoDB on Replit"""
    try:
        print("🔧 Setting up MongoDB for Replit...")
        
        # Create MongoDB data directory
        os.makedirs('/tmp/mongodb', exist_ok=True)
        
        # Download and extract MongoDB (Community Edition)
        print("📥 Downloading MongoDB...")
        subprocess.run([
            'curl', '-L', 
            'https://fastdl.mongodb.org/linux/mongodb-linux-x86_64-ubuntu2004-7.0.4.tgz',
            '-o', '/tmp/mongodb.tgz'
        ], check=True)
        
        print("📦 Extracting MongoDB...")
        subprocess.run([
            'tar', '-xzf', '/tmp/mongodb.tgz', 
            '-C', '/tmp/', '--strip-components=1'
        ], check=True)
        
        # Create MongoDB configuration
        mongo_config = """
systemLog:
  destination: file
  path: /tmp/mongodb/mongod.log
  logAppend: true
storage:
  dbPath: /tmp/mongodb/data
net:
  port: 27017
  bindIp: 127.0.0.1
processManagement:
  fork: false
"""
        
        os.makedirs('/tmp/mongodb/data', exist_ok=True)
        with open('/tmp/mongodb/mongod.conf', 'w') as f:
            f.write(mongo_config)
        
        print("✅ MongoDB setup completed!")
        print("🚀 You can now start MongoDB with: /tmp/bin/mongod --config /tmp/mongodb/mongod.conf")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ MongoDB setup failed: {e}")
        return False

def start_mongodb():
    """Start MongoDB server"""
    try:
        print("🚀 Starting MongoDB server...")
        
        # Start MongoDB in the background
        subprocess.Popen([
            '/tmp/bin/mongod', 
            '--config', '/tmp/mongodb/mongod.conf'
        ])
        
        print("✅ MongoDB server started!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Failed to start MongoDB: {e}")
        return False

def test_mongodb_connection():
    """Test MongoDB connection"""
    try:
        print("🔍 Testing MongoDB connection...")
        
        if mongodb_handler.is_connected():
            print("✅ MongoDB connection successful!")
            
            # Show database stats
            stats = mongodb_handler.db.command("dbstats")
            print(f"📊 Database: {mongodb_handler.database_name}")
            print(f"   • Collections: {stats.get('collections', 0)}")
            print(f"   • Objects: {stats.get('objects', 0)}")
            print(f"   • Data Size: {stats.get('dataSize', 0)} bytes")
            
            return True
        else:
            print("❌ MongoDB connection failed!")
            return False
            
    except Exception as e:
        logger.error(f"❌ MongoDB connection test failed: {e}")
        return False

def main():
    """Main setup function"""
    print("🔧 MongoDB Setup for Discord Bot")
    print("=" * 40)
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "install":
            install_mongodb()
        elif command == "start":
            start_mongodb()
        elif command == "test":
            test_mongodb_connection()
        else:
            print("Usage: python setup_mongodb.py [install|start|test]")
    else:
        # Run full setup
        if install_mongodb():
            if start_mongodb():
                import time
                time.sleep(3)  # Wait for MongoDB to start
                test_mongodb_connection()

if __name__ == "__main__":
    main()
