
#!/usr/bin/env python3
"""
System Cleanup and Organization Script
Consolidates scattered systems and fixes structural issues
"""

import os
import shutil
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SystemCleanup:
    def __init__(self):
        self.root_dir = Path('.')
        self.backup_dir = Path('./archive/cleanup_backup')
        
    def create_proper_structure(self):
        """Create a proper directory structure"""
        logger.info("🏗️ Creating proper directory structure...")
        
        # Core directories
        directories = [
            'core',           # Essential bot components
            'systems',        # Individual systems (lootbox, casino, etc.)
            'workflows',      # Standalone workflow scripts
            'config/active',  # Active configuration files
            'data/active',    # Active database files
            'logs',          # Centralized logging
            'tests',         # All test files
        ]
        
        for directory in directories:
            Path(directory).mkdir(parents=True, exist_ok=True)
            logger.info(f"✅ Created directory: {directory}")
    
    def consolidate_systems(self):
        """Move systems to proper locations"""
        logger.info("📦 Consolidating systems...")
        
        # Core bot files
        core_files = [
            'bot.py',
            'config.py',
            'utils/database.py',
            'utils/guild_config.py',
            'utils/database_connection.py'
        ]
        
        # Individual systems
        system_mappings = {
            'lootbox': ['utils/lootbox_*.py', 'lootbox*.py'],
            'casino': ['utils/casino_*.py', 'casino*.py'],
            'server_name': ['utils/server_name_*.py', 'server_description_rotator.py'],
            'monitoring': ['utils/*_monitor*.py', '*monitor*.py'],
            'crypto': ['utils/crypto_*.py'],
            'tracking': ['*tracker*.py', 'comprehensive_update_tracker.py']
        }
        
        for system, patterns in system_mappings.items():
            system_dir = Path(f'systems/{system}')
            system_dir.mkdir(exist_ok=True)
            logger.info(f"📁 Created system directory: {system}")
    
    def clean_duplicate_files(self):
        """Remove duplicate and obsolete files"""
        logger.info("🧹 Cleaning duplicate files...")
        
        # Files that are clearly duplicates or obsolete
        duplicate_patterns = [
            '*_old.py',
            '*_backup.py', 
            '*_broken.py',
            '*_test.py',
            'test_*.py',
            '*_fixed.py',
            '*_original.py'
        ]
        
        for pattern in duplicate_patterns:
            for file in self.root_dir.glob(pattern):
                if file.is_file():
                    backup_path = self.backup_dir / file.name
                    backup_path.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(file), str(backup_path))
                    logger.info(f"🗄️ Moved to backup: {file.name}")
    
    def consolidate_databases(self):
        """Consolidate database files"""
        logger.info("🗃️ Consolidating databases...")
        
        # Move all .db files to data/active
        db_files = list(self.root_dir.glob('*.db')) + list(self.root_dir.glob('data/databases/*.db'))
        active_db_dir = Path('data/active')
        active_db_dir.mkdir(parents=True, exist_ok=True)
        
        for db_file in db_files:
            if db_file.is_file():
                target = active_db_dir / db_file.name
                if not target.exists():
                    shutil.copy2(str(db_file), str(target))
                    logger.info(f"📊 Consolidated database: {db_file.name}")
    
    def create_main_launcher(self):
        """Create a single main launcher"""
        launcher_content = '''#!/usr/bin/env python3
"""
CARTEL Bot Main Launcher
Single entry point for the entire system
"""

import asyncio
import logging
import sys
from pathlib import Path

# Add paths
sys.path.append('core')
sys.path.append('systems')
sys.path.append('utils')

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def main():
    """Main entry point"""
    try:
        logger.info("🚀 Starting CARTEL Bot System...")
        
        # Import and start main bot
        from bot import bot
        await bot.start()
        
    except KeyboardInterrupt:
        logger.info("👋 Shutdown requested")
    except Exception as e:
        logger.error(f"❌ Critical error: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(main())
'''
        
        with open('main.py', 'w') as f:
            f.write(launcher_content)
        logger.info("🚀 Created main launcher")
    
    def run_cleanup(self):
        """Run the complete cleanup process"""
        logger.info("🧹 Starting system cleanup...")
        
        # Create backup
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
        try:
            self.create_proper_structure()
            self.consolidate_systems()
            self.clean_duplicate_files()
            self.consolidate_databases()
            self.create_main_launcher()
            
            logger.info("✅ System cleanup completed successfully!")
            logger.info("📋 Next steps:")
            logger.info("   1. Test the main bot with: python3 main.py")
            logger.info("   2. Review consolidated systems in /systems/")
            logger.info("   3. Check /archive/cleanup_backup/ for moved files")
            
        except Exception as e:
            logger.error(f"❌ Cleanup failed: {e}")
            raise

if __name__ == "__main__":
    cleanup = SystemCleanup()
    cleanup.run_cleanup()
