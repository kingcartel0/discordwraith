#!/usr/bin/env python3
"""
SQLite to PostgreSQL Migration Script
Migrates all local SQLite databases to PostgreSQL
"""

import os
import sys
import logging
from datetime import datetime

# Import our migration modules
from backup_sqlite_databases import backup_sqlite_databases
from comprehensive_database_migration import DatabaseMigration

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('sqlite_migration.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class SQLiteToPostgresMigration:
    """Handle SQLite to PostgreSQL migration"""
    
    def __init__(self):
        self.start_time = datetime.now()
        self.migration_log = []
        self.errors = []
        
    def log_step(self, step: str, status: str, details: str = ""):
        """Log migration step"""
        entry = {
            'timestamp': datetime.now(),
            'step': step,
            'status': status,
            'details': details
        }
        self.migration_log.append(entry)
        
        if status == 'SUCCESS':
            logger.info(f"✓ {step}: {details}")
        elif status == 'FAILED':
            logger.error(f"✗ {step}: {details}")
            self.errors.append(f"{step}: {details}")
        else:
            logger.info(f"→ {step}: {details}")
    
    def check_prerequisites(self) -> bool:
        """Check if prerequisites are met"""
        self.log_step("Prerequisites Check", "STARTED", "Checking environment and dependencies")
        
        try:
            # Check DATABASE_URL
            if not os.getenv('DATABASE_URL'):
                self.log_step("Prerequisites Check", "FAILED", "DATABASE_URL environment variable not set")
                return False
            
            # Check PostgreSQL connectivity
            import psycopg2
            try:
                conn = psycopg2.connect(os.getenv('DATABASE_URL'))
                conn.close()
                self.log_step("PostgreSQL Connection", "SUCCESS", "Connection established")
            except Exception as e:
                self.log_step("PostgreSQL Connection", "FAILED", f"Cannot connect: {e}")
                return False
            
            self.log_step("Prerequisites Check", "SUCCESS", "All prerequisites met")
            return True
            
        except Exception as e:
            self.log_step("Prerequisites Check", "FAILED", f"Unexpected error: {e}")
            return False
    
    def backup_sqlite_phase(self) -> bool:
        """Phase 1: Backup SQLite databases"""
        self.log_step("SQLite Backup Phase", "STARTED", "Creating backups of existing SQLite databases")
        
        try:
            backup_file = backup_sqlite_databases()
            if backup_file:
                self.log_step("SQLite Backup Phase", "SUCCESS", f"Backup created: {backup_file}")
                return True
            else:
                self.log_step("SQLite Backup Phase", "WARNING", "No SQLite databases found to backup")
                return True
                
        except Exception as e:
            self.log_step("SQLite Backup Phase", "FAILED", f"Error during backup: {e}")
            return False
    
    def sqlite_migration_phase(self) -> bool:
        """Phase 2: Migrate from SQLite databases"""
        self.log_step("SQLite Migration Phase", "STARTED", "Migrating data from local SQLite databases")
        
        try:
            sqlite_migration = DatabaseMigration()
            sqlite_migration.run_full_migration()
            
            # Check if migration was successful
            total_rows = sum(stats['total_rows'] for stats in sqlite_migration.migration_stats.values())
            total_databases = len(sqlite_migration.migration_stats)
            
            if total_rows > 0:
                self.log_step("SQLite Migration Phase", "SUCCESS", 
                            f"Migrated {total_rows} rows from {total_databases} databases")
                
                # Store detailed stats for report
                self.sqlite_stats = sqlite_migration.migration_stats
                self.sqlite_errors = sqlite_migration.errors
                return True
            else:
                self.log_step("SQLite Migration Phase", "SUCCESS", "No SQLite data found to migrate")
                self.sqlite_stats = {}
                self.sqlite_errors = []
                return True
                
        except Exception as e:
            self.log_step("SQLite Migration Phase", "FAILED", f"Error during migration: {e}")
            return False
    
    def generate_final_report(self):
        """Generate comprehensive migration report"""
        self.log_step("Final Report Generation", "STARTED", "Generating comprehensive migration report")
        
        try:
            end_time = datetime.now()
            duration = end_time - self.start_time
            
            report = f"""
{'='*100}
SQLITE TO POSTGRESQL MIGRATION REPORT
{'='*100}

Migration Start Time: {self.start_time}
Migration End Time: {end_time}
Total Duration: {duration}

MIGRATION PHASES:
"""
            
            for entry in self.migration_log:
                status_symbol = "✓" if entry['status'] == 'SUCCESS' else "✗" if entry['status'] == 'FAILED' else "→"
                report += f"{status_symbol} {entry['timestamp'].strftime('%H:%M:%S')} - {entry['step']}: {entry['details']}\n"
            
            # Add SQLite migration details
            if hasattr(self, 'sqlite_stats'):
                report += f"\nSQLITE MIGRATION DETAILS:\n"
                total_rows = 0
                
                for db_name, stats in self.sqlite_stats.items():
                    report += f"\nDatabase: {db_name}\n"
                    report += f"  Total rows migrated: {stats['total_rows']}\n"
                    report += f"  Tables migrated: {len(stats['tables'])}\n"
                    
                    for table_name, table_stats in stats['tables'].items():
                        report += f"    {table_name} -> {table_stats['pg_table_name']} ({table_stats['row_count']} rows)\n"
                    
                    if stats['errors']:
                        report += f"  Errors: {len(stats['errors'])}\n"
                        for error in stats['errors']:
                            report += f"    - {error}\n"
                    
                    total_rows += stats['total_rows']
                
                report += f"\nSQLite Migration Summary:\n"
                report += f"  Databases processed: {len(self.sqlite_stats)}\n"
                report += f"  Total rows migrated: {total_rows}\n"
            
            if self.errors or (hasattr(self, 'sqlite_errors') and self.sqlite_errors):
                all_errors = self.errors + (self.sqlite_errors if hasattr(self, 'sqlite_errors') else [])
                report += f"\nERRORS ENCOUNTERED ({len(all_errors)}):\n"
                for i, error in enumerate(all_errors, 1):
                    report += f"{i}. {error}\n"
            
            # Check final database state
            try:
                import psycopg2
                conn = psycopg2.connect(os.getenv('DATABASE_URL'))
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT table_name 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    AND table_type = 'BASE TABLE'
                    ORDER BY table_name
                """)
                
                tables = cursor.fetchall()
                
                report += f"\nFINAL DATABASE STATE:\n"
                report += f"Total Tables: {len(tables)}\n"
                
                for table_row in tables:
                    table_name = table_row[0]
                    try:
                        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                        result = cursor.fetchone()
                        row_count = result[0] if result else 0
                        report += f"  {table_name}: {row_count} rows\n"
                    except Exception as e:
                        report += f"  {table_name}: Error counting rows ({e})\n"
                
                conn.close()
                
            except Exception as e:
                report += f"\nError generating database state report: {e}\n"
            
            report += f"\n{'='*100}\n"
            
            # Write report to file
            report_filename = f"sqlite_migration_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            with open(report_filename, 'w') as f:
                f.write(report)
            
            print(report)
            self.log_step("Final Report Generation", "SUCCESS", f"Report saved to {report_filename}")
            
        except Exception as e:
            self.log_step("Final Report Generation", "FAILED", f"Error generating report: {e}")
    
    def run_migration(self):
        """Run the complete migration process"""
        logger.info("Starting SQLite to PostgreSQL Migration Process")
        print("\n" + "="*100)
        print("SQLITE TO POSTGRESQL MIGRATION PROCESS")
        print("="*100)
        
        # Phase 0: Prerequisites
        if not self.check_prerequisites():
            logger.error("Prerequisites check failed. Aborting migration.")
            return False
        
        # Phase 1: Backup SQLite
        if not self.backup_sqlite_phase():
            logger.warning("SQLite backup failed, but continuing with migration")
        
        # Phase 2: SQLite Migration
        sqlite_success = self.sqlite_migration_phase()
        
        # Phase 3: Final Report
        self.generate_final_report()
        
        if sqlite_success:
            logger.info("Migration completed successfully!")
            print("\n✓ Migration completed successfully!")
            if self.errors or (hasattr(self, 'sqlite_errors') and self.sqlite_errors):
                all_errors = self.errors + (self.sqlite_errors if hasattr(self, 'sqlite_errors') else [])
                print(f"Note: {len(all_errors)} errors occurred. Check the report for details.")
        else:
            logger.error("Migration failed!")
            print("\n✗ Migration failed!")
        
        return sqlite_success

def main():
    """Main migration function"""
    try:
        migration = SQLiteToPostgresMigration()
        success = migration.run_migration()
        return 0 if success else 1
        
    except KeyboardInterrupt:
        logger.info("Migration interrupted by user")
        print("\nMigration interrupted by user")
        return 1
        
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        print(f"Migration failed: {e}")
        return 1

if __name__ == "__main__":
    exit(main())