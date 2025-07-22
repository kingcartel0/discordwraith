#!/usr/bin/env python3
"""
Complete Migration Orchestrator
Handles all database migrations in proper sequence:
1. Backup existing SQLite databases
2. Migrate from external PostgreSQL
3. Migrate from local SQLite databases
4. Generate comprehensive reports
"""

import os
import sys
import logging
from datetime import datetime
import subprocess

# Import our migration modules
from backup_sqlite_databases import backup_sqlite_databases
from external_postgres_migration import ExternalPostgresMigration
from comprehensive_database_migration import DatabaseMigration

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('complete_migration.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class CompleteMigrationOrchestrator:
    """Orchestrates all database migrations"""
    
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
        """Check if all prerequisites are met"""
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
                self.log_step("Local PostgreSQL Connection", "SUCCESS", "Connection established")
            except Exception as e:
                self.log_step("Local PostgreSQL Connection", "FAILED", f"Cannot connect: {e}")
                return False
            
            # Check external PostgreSQL connectivity
            try:
                external_url = "postgresql://neondb_owner:npg_mHCJN5PjT6UY@ep-damp-butterfly-adg4893u.c-2.us-east-1.aws.neon.tech/neondb?sslmode=require"
                conn = psycopg2.connect(external_url)
                conn.close()
                self.log_step("External PostgreSQL Connection", "SUCCESS", "Connection established")
            except Exception as e:
                self.log_step("External PostgreSQL Connection", "FAILED", f"Cannot connect: {e}")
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
                self.log_step("SQLite Backup Phase", "FAILED", "Backup creation failed")
                return False
                
        except Exception as e:
            self.log_step("SQLite Backup Phase", "FAILED", f"Error during backup: {e}")
            return False
    
    def external_postgres_phase(self) -> bool:
        """Phase 2: Migrate from external PostgreSQL"""
        self.log_step("External PostgreSQL Migration", "STARTED", "Migrating data from external PostgreSQL database")
        
        try:
            external_migration = ExternalPostgresMigration()
            external_migration.run_migration()
            
            # Check if migration was successful
            total_tables = len(external_migration.migration_stats)
            successful_tables = sum(1 for stats in external_migration.migration_stats.values() if stats['status'] == 'SUCCESS')
            
            if successful_tables > 0:
                self.log_step("External PostgreSQL Migration", "SUCCESS", 
                            f"Migrated {successful_tables}/{total_tables} tables successfully")
                return True
            else:
                self.log_step("External PostgreSQL Migration", "FAILED", "No tables migrated successfully")
                return False
                
        except Exception as e:
            self.log_step("External PostgreSQL Migration", "FAILED", f"Error during migration: {e}")
            return False
    
    def sqlite_migration_phase(self) -> bool:
        """Phase 3: Migrate from SQLite databases"""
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
                return True
            else:
                self.log_step("SQLite Migration Phase", "SUCCESS", "No SQLite data found to migrate")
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
COMPLETE DATABASE MIGRATION REPORT
{'='*100}

Migration Start Time: {self.start_time}
Migration End Time: {end_time}
Total Duration: {duration}

MIGRATION PHASES:
"""
            
            for entry in self.migration_log:
                status_symbol = "✓" if entry['status'] == 'SUCCESS' else "✗" if entry['status'] == 'FAILED' else "→"
                report += f"{status_symbol} {entry['timestamp'].strftime('%H:%M:%S')} - {entry['step']}: {entry['details']}\n"
            
            if self.errors:
                report += f"\nERRORS ENCOUNTERED ({len(self.errors)}):\n"
                for i, error in enumerate(self.errors, 1):
                    report += f"{i}. {error}\n"
            
            # Check final database state
            try:
                import psycopg2
                conn = psycopg2.connect(os.getenv('DATABASE_URL'))
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT table_name, 
                           COALESCE(
                               (SELECT COUNT(*) 
                                FROM information_schema.columns 
                                WHERE table_name = t.table_name), 0
                           ) as column_count
                    FROM information_schema.tables t
                    WHERE table_schema = 'public' 
                    AND table_type = 'BASE TABLE'
                    ORDER BY table_name
                """)
                
                tables = cursor.fetchall()
                
                report += f"\nFINAL DATABASE STATE:\n"
                report += f"Total Tables: {len(tables)}\n"
                
                for table_name, column_count in tables:
                    try:
                        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                        result = cursor.fetchone()
                        row_count = result[0] if result else 0
                        report += f"  {table_name}: {row_count} rows, {column_count} columns\n"
                    except Exception as e:
                        report += f"  {table_name}: Error counting rows ({e})\n"
                
                conn.close()
                
            except Exception as e:
                report += f"\nError generating database state report: {e}\n"
            
            report += f"\n{'='*100}\n"
            
            # Write report to file
            report_filename = f"migration_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            with open(report_filename, 'w') as f:
                f.write(report)
            
            print(report)
            self.log_step("Final Report Generation", "SUCCESS", f"Report saved to {report_filename}")
            
        except Exception as e:
            self.log_step("Final Report Generation", "FAILED", f"Error generating report: {e}")
    
    def run_complete_migration(self):
        """Run the complete migration process"""
        logger.info("Starting Complete Database Migration Process")
        print("\n" + "="*100)
        print("COMPLETE DATABASE MIGRATION PROCESS")
        print("="*100)
        
        # Phase 0: Prerequisites
        if not self.check_prerequisites():
            logger.error("Prerequisites check failed. Aborting migration.")
            return False
        
        # Phase 1: Backup SQLite
        if not self.backup_sqlite_phase():
            logger.warning("SQLite backup failed, but continuing with migration")
        
        # Phase 2: External PostgreSQL Migration
        external_success = self.external_postgres_phase()
        
        # Phase 3: SQLite Migration
        sqlite_success = self.sqlite_migration_phase()
        
        # Phase 4: Final Report
        self.generate_final_report()
        
        # Determine overall success
        overall_success = external_success or sqlite_success
        
        if overall_success:
            logger.info("Migration completed successfully!")
            print("\n✓ Migration completed successfully!")
            if self.errors:
                print(f"Note: {len(self.errors)} non-critical errors occurred. Check the report for details.")
        else:
            logger.error("Migration failed!")
            print("\n✗ Migration failed!")
        
        return overall_success

def main():
    """Main migration orchestrator"""
    try:
        orchestrator = CompleteMigrationOrchestrator()
        success = orchestrator.run_complete_migration()
        return 0 if success else 1
        
    except KeyboardInterrupt:
        logger.info("Migration interrupted by user")
        print("\nMigration interrupted by user")
        return 1
        
    except Exception as e:
        logger.error(f"Migration orchestrator failed: {e}")
        print(f"Migration orchestrator failed: {e}")
        return 1

if __name__ == "__main__":
    exit(main())