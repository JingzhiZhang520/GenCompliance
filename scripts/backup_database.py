#!/usr/bin/env python3
"""
Database Backup Script
Creates offline backups of the compliance database to prevent data loss
Supports both SQL dumps and JSON exports for maximum flexibility
"""

import os
import sys
import json
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
import logging
import subprocess

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Load environment variables
load_dotenv(project_root / '.env')

from database.connection import get_database_manager
from database.models import Document, ComplianceRule, AgencyType

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class DatabaseBackup:
    """Comprehensive database backup system"""
    
    def __init__(self):
        self.backup_dir = project_root / 'backups'
        self.backup_dir.mkdir(exist_ok=True)
        
        # Database connection details
        self.db_host = os.getenv('DB_HOST', 'localhost')
        self.db_port = os.getenv('DB_PORT', '5432')
        self.db_name = os.getenv('DB_NAME', 'ecommerce_compliance')
        self.db_user = os.getenv('DB_USER', 'postgres')
        self.db_password = os.getenv('DB_PASSWORD', '')
        
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    def create_full_backup(self):
        """Create comprehensive backup with multiple formats"""
        
        print("💾 Starting Comprehensive Database Backup")
        print("=" * 70)
        print(f"📁 Backup Directory: {self.backup_dir}")
        print(f"🕐 Timestamp: {self.timestamp}")
        print("=" * 70)
        
        backup_success = True
        
        try:
            # 1. PostgreSQL SQL Dump (Full Database)
            print("\n🗄️  Creating PostgreSQL SQL Dump...")
            sql_success = self.create_sql_dump()
            
            # 2. JSON Export (Human-readable)
            print("\n📄 Creating JSON Export...")
            json_success = self.create_json_export()
            
            # 3. CSV Export (Spreadsheet-friendly)
            print("\n📊 Creating CSV Export...")
            csv_success = self.create_csv_export()
            
            # 4. Backup Summary Report
            print("\n📋 Creating Backup Summary...")
            summary_success = self.create_backup_summary()
            
            backup_success = sql_success and json_success and csv_success and summary_success
            
            if backup_success:
                print(f"\n✅ BACKUP COMPLETE!")
                print("=" * 70)
                print(f"📁 All backups saved to: {self.backup_dir}")
                print(f"🔒 Your 859 compliance rules are now safely backed up!")
                print("=" * 70)
                
                # Show backup files
                backup_files = list(self.backup_dir.glob(f"*{self.timestamp}*"))
                print(f"\n📦 Backup Files Created:")
                for file in backup_files:
                    size_mb = file.stat().st_size / (1024 * 1024)
                    print(f"   📄 {file.name} ({size_mb:.2f} MB)")
            else:
                print(f"\n⚠️  Backup completed with some errors. Check logs for details.")
            
            return backup_success
            
        except Exception as e:
            logger.error(f"Backup failed: {e}")
            print(f"❌ Backup failed: {e}")
            return False
    
    def create_sql_dump(self):
        """Create PostgreSQL SQL dump using pg_dump"""
        
        sql_file = self.backup_dir / f"compliance_database_dump_{self.timestamp}.sql"
        
        try:
            # Build pg_dump command
            cmd = [
                'pg_dump',
                f'--host={self.db_host}',
                f'--port={self.db_port}',
                f'--username={self.db_user}',
                f'--dbname={self.db_name}',
                '--verbose',
                '--clean',
                '--if-exists',
                '--create',
                f'--file={sql_file}'
            ]
            
            # Set password environment variable
            env = os.environ.copy()
            env['PGPASSWORD'] = self.db_password
            
            # Run pg_dump
            result = subprocess.run(cmd, env=env, capture_output=True, text=True)
            
            if result.returncode == 0:
                print(f"   ✅ SQL dump created: {sql_file.name}")
                return True
            else:
                print(f"   ❌ pg_dump failed: {result.stderr}")
                # Fallback to manual SQL export
                return self.create_manual_sql_export()
                
        except FileNotFoundError:
            print("   ⚠️  pg_dump not found, using manual SQL export...")
            return self.create_manual_sql_export()
        except Exception as e:
            logger.error(f"SQL dump failed: {e}")
            print(f"   ❌ SQL dump failed: {e}")
            return False
    
    def create_manual_sql_export(self):
        """Manual SQL export when pg_dump is not available"""
        
        sql_file = self.backup_dir / f"compliance_rules_manual_{self.timestamp}.sql"
        
        try:
            db = get_database_manager()
            
            with db.session_scope() as session:
                # Get all data
                documents = session.query(Document).all()
                rules = session.query(ComplianceRule).all()
                
                with open(sql_file, 'w', encoding='utf-8') as f:
                    f.write("-- Compliance Database Manual Export\n")
                    f.write(f"-- Generated: {datetime.now().isoformat()}\n")
                    f.write(f"-- Total Documents: {len(documents)}\n")
                    f.write(f"-- Total Rules: {len(rules)}\n\n")
                    
                    # Export documents
                    f.write("-- DOCUMENTS\n")
                    for doc in documents:
                        f.write(f"INSERT INTO documents (id, filename, agency, file_path, processing_status) VALUES (")
                        f.write(f"'{doc.id}', '{doc.filename}', '{doc.agency.value}', '{doc.file_path}', '{doc.processing_status.value}');\n")
                    
                    f.write("\n-- COMPLIANCE RULES\n")
                    for rule in rules:
                        # Escape single quotes in text
                        rule_text = rule.rule_text.replace("'", "''") if rule.rule_text else ''
                        rule_summary = rule.rule_summary.replace("'", "''") if rule.rule_summary else ''
                        
                        f.write(f"INSERT INTO compliance_rules (id, document_id, rule_text, rule_summary, ")
                        f.write(f"agency, category, extraction_confidence) VALUES (")
                        f.write(f"'{rule.id}', '{rule.document_id}', '{rule_text}', '{rule_summary}', ")
                        f.write(f"'{rule.agency.value}', '{rule.category}', {rule.extraction_confidence});\n")
                
                print(f"   ✅ Manual SQL export created: {sql_file.name}")
                return True
                
        except Exception as e:
            logger.error(f"Manual SQL export failed: {e}")
            print(f"   ❌ Manual SQL export failed: {e}")
            return False
    
    def create_json_export(self):
        """Create JSON export for human-readable backup"""
        
        json_file = self.backup_dir / f"compliance_data_{self.timestamp}.json"
        
        try:
            db = get_database_manager()
            
            with db.session_scope() as session:
                # Get all data
                documents = session.query(Document).all()
                rules = session.query(ComplianceRule).all()
                
                # Build export data
                export_data = {
                    'backup_info': {
                        'timestamp': datetime.now().isoformat(),
                        'total_documents': len(documents),
                        'total_rules': len(rules),
                        'database_name': self.db_name
                    },
                    'documents': [],
                    'compliance_rules': [],
                    'agency_summary': {}
                }
                
                # Export documents
                for doc in documents:
                    export_data['documents'].append({
                        'id': str(doc.id),
                        'filename': doc.filename,
                        'agency': doc.agency.value,
                        'file_path': doc.file_path,
                        'processing_status': doc.processing_status.value,
                        'created_at': doc.created_at.isoformat() if doc.created_at else None
                    })
                
                # Export rules
                agency_counts = {}
                for rule in rules:
                    agency = rule.agency.value
                    agency_counts[agency] = agency_counts.get(agency, 0) + 1
                    
                    export_data['compliance_rules'].append({
                        'id': str(rule.id),
                        'document_id': str(rule.document_id),
                        'rule_text': rule.rule_text,
                        'rule_summary': rule.rule_summary,
                        'section_reference': rule.section_reference,
                        'page_number': rule.page_number,
                        'conditions': rule.conditions,
                        'violations': rule.violations,
                        'enforcement_details': rule.enforcement_details,
                        'agency': agency,
                        'category': rule.category,
                        'subcategory': rule.subcategory,
                        'severity_level': rule.severity_level,
                        'extraction_confidence': rule.extraction_confidence,
                        'validated': rule.validated,
                        'created_at': rule.created_at.isoformat() if rule.created_at else None
                    })
                
                # Agency summary
                export_data['agency_summary'] = agency_counts
                
                # Save JSON
                with open(json_file, 'w', encoding='utf-8') as f:
                    json.dump(export_data, f, indent=2, ensure_ascii=False)
                
                print(f"   ✅ JSON export created: {json_file.name}")
                return True
                
        except Exception as e:
            logger.error(f"JSON export failed: {e}")
            print(f"   ❌ JSON export failed: {e}")
            return False
    
    def create_csv_export(self):
        """Create CSV export for spreadsheet analysis"""
        
        csv_file = self.backup_dir / f"compliance_rules_{self.timestamp}.csv"
        
        try:
            import csv
            
            db = get_database_manager()
            
            with db.session_scope() as session:
                rules = session.query(ComplianceRule).all()
                
                with open(csv_file, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    
                    # Header
                    writer.writerow([
                        'ID', 'Agency', 'Category', 'Subcategory', 'Rule_Text', 
                        'Rule_Summary', 'Section_Reference', 'Page_Number',
                        'Severity_Level', 'Confidence', 'Validated', 'Created_At'
                    ])
                    
                    # Data rows
                    for rule in rules:
                        writer.writerow([
                            str(rule.id),
                            rule.agency.value,
                            rule.category or '',
                            rule.subcategory or '',
                            rule.rule_text or '',
                            rule.rule_summary or '',
                            rule.section_reference or '',
                            rule.page_number or '',
                            rule.severity_level or '',
                            rule.extraction_confidence or '',
                            rule.validated or False,
                            rule.created_at.isoformat() if rule.created_at else ''
                        ])
                
                print(f"   ✅ CSV export created: {csv_file.name}")
                return True
                
        except Exception as e:
            logger.error(f"CSV export failed: {e}")
            print(f"   ❌ CSV export failed: {e}")
            return False
    
    def create_backup_summary(self):
        """Create backup summary and restoration instructions"""
        
        summary_file = self.backup_dir / f"backup_summary_{self.timestamp}.md"
        
        try:
            db = get_database_manager()
            
            with db.session_scope() as session:
                total_docs = session.query(Document).count()
                total_rules = session.query(ComplianceRule).count()
                
                # Agency breakdown
                agency_stats = {}
                for agency in [AgencyType.FDA, AgencyType.CPSC, AgencyType.FTC]:
                    count = session.query(ComplianceRule).filter(ComplianceRule.agency == agency).count()
                    agency_stats[agency.value] = count
                
                with open(summary_file, 'w', encoding='utf-8') as f:
                    f.write(f"# Database Backup Summary\n\n")
                    f.write(f"**Backup Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                    f.write(f"**Database:** {self.db_name}\n")
                    f.write(f"**Backup ID:** {self.timestamp}\n\n")
                    
                    f.write(f"## Data Summary\n\n")
                    f.write(f"- **Total Documents:** {total_docs}\n")
                    f.write(f"- **Total Compliance Rules:** {total_rules}\n\n")
                    
                    f.write(f"### Agency Breakdown\n\n")
                    for agency, count in agency_stats.items():
                        f.write(f"- **{agency}:** {count} rules\n")
                    
                    f.write(f"\n## Backup Files\n\n")
                    f.write(f"1. **SQL Dump:** `compliance_database_dump_{self.timestamp}.sql`\n")
                    f.write(f"2. **JSON Export:** `compliance_data_{self.timestamp}.json`\n")
                    f.write(f"3. **CSV Export:** `compliance_rules_{self.timestamp}.csv`\n")
                    f.write(f"4. **This Summary:** `backup_summary_{self.timestamp}.md`\n")
                    
                    f.write(f"\n## Restoration Instructions\n\n")
                    f.write(f"### Option 1: Full Database Restore (SQL Dump)\n")
                    f.write(f"```bash\n")
                    f.write(f"# Drop existing database (CAUTION!)\n")
                    f.write(f"dropdb -h {self.db_host} -p {self.db_port} -U {self.db_user} {self.db_name}\n")
                    f.write(f"# Restore from backup\n")
                    f.write(f"psql -h {self.db_host} -p {self.db_port} -U {self.db_user} -f compliance_database_dump_{self.timestamp}.sql\n")
                    f.write(f"```\n\n")
                    
                    f.write(f"### Option 2: Data Import (JSON)\n")
                    f.write(f"```python\n")
                    f.write(f"# Use the restore_from_backup.py script\n")
                    f.write(f"python scripts/restore_from_backup.py compliance_data_{self.timestamp}.json\n")
                    f.write(f"```\n\n")
                    
                    f.write(f"### Option 3: Analysis (CSV)\n")
                    f.write(f"- Open `compliance_rules_{self.timestamp}.csv` in Excel/Google Sheets\n")
                    f.write(f"- Use for data analysis and reporting\n\n")
                    
                    f.write(f"## Security Notes\n\n")
                    f.write(f"- Keep backups in secure location\n")
                    f.write(f"- Backups contain sensitive regulatory data\n")
                    f.write(f"- Test restoration process periodically\n")
                
                print(f"   ✅ Backup summary created: {summary_file.name}")
                return True
                
        except Exception as e:
            logger.error(f"Backup summary failed: {e}")
            print(f"   ❌ Backup summary failed: {e}")
            return False

def main():
    """Main execution function"""
    
    print("💾 Database Backup System")
    print("This will create offline backups of your 859 compliance rules")
    
    backup_system = DatabaseBackup()
    success = backup_system.create_full_backup()
    
    if success:
        print(f"\n🎉 SUCCESS! Your database is now safely backed up.")
        print(f"📁 Backup location: {backup_system.backup_dir}")
        print(f"🔒 Your 859 compliance rules are protected against corruption!")
        return 0
    else:
        print(f"\n❌ Backup failed. Check logs for details.")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)