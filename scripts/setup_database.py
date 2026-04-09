#!/usr/bin/env python3
"""
Database Setup Script for E-Commerce Compliance System
Creates database schema, tables, and initial configuration
"""

import os
import sys
from pathlib import Path
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def create_database(db_config):
    """Create the compliance database if it doesn't exist"""
    print("🔧 Creating database...")
    
    # Connect to PostgreSQL server (not specific database)
    server_url = f"postgresql://{db_config['user']}:{db_config['password']}@{db_config['host']}:{db_config['port']}/postgres"
    
    try:
        # Connect to PostgreSQL server
        conn = psycopg2.connect(
            host=db_config['host'],
            port=db_config['port'],
            user=db_config['user'],
            password=db_config['password'],
            database='postgres'
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        
        # Check if database exists
        cursor.execute("SELECT 1 FROM pg_catalog.pg_database WHERE datname = %s", (db_config['database'],))
        exists = cursor.fetchone()
        
        if not exists:
            cursor.execute(f"CREATE DATABASE {db_config['database']}")
            print(f"✅ Database '{db_config['database']}' created successfully")
        else:
            print(f"✅ Database '{db_config['database']}' already exists")
            
        cursor.close()
        conn.close()
        
    except psycopg2.Error as e:
        print(f"❌ Error creating database: {e}")
        return False
    
    return True

def setup_extensions(db_url):
    """Set up PostgreSQL extensions (pgvector if available)"""
    print("🔧 Setting up database extensions...")
    
    try:
        engine = create_engine(db_url)
        with engine.connect() as conn:
            # Try to create pgvector extension (optional)
            try:
                conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
                print("✅ pgvector extension enabled")
            except SQLAlchemyError:
                print("⚠️  pgvector extension not available (optional)")
            
            # Create other useful extensions
            try:
                conn.execute(text("CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\""))
                print("✅ uuid-ossp extension enabled")
            except SQLAlchemyError:
                print("⚠️  uuid-ossp extension not available")
                
            conn.commit()
            
    except SQLAlchemyError as e:
        print(f"❌ Error setting up extensions: {e}")
        return False
    
    return True

def create_tables(db_url):
    """Create database tables using SQLAlchemy"""
    print("🔧 Creating database tables...")
    
    try:
        from database.models import Base
        engine = create_engine(db_url)
        Base.metadata.create_all(engine)
        print("✅ Database tables created successfully")
        return True
        
    except ImportError:
        print("⚠️  Database models not yet implemented. Skipping table creation.")
        return True
    except SQLAlchemyError as e:
        print(f"❌ Error creating tables: {e}")
        return False

def test_connection(db_url):
    """Test database connection"""
    print("🔧 Testing database connection...")
    
    try:
        engine = create_engine(db_url)
        with engine.connect() as conn:
            result = conn.execute(text("SELECT version()"))
            version = result.fetchone()[0]
            print(f"✅ Connected to PostgreSQL: {version}")
            return True
            
    except SQLAlchemyError as e:
        print(f"❌ Database connection failed: {e}")
        return False

def main():
    """Main setup function"""
    print("🚀 Starting PostgreSQL Database Setup for E-Commerce Compliance System")
    print("=" * 70)
    
    # Database configuration
    db_config = {
        'host': os.getenv('DB_HOST', 'localhost'),
        'port': os.getenv('DB_PORT', '5432'),
        'user': os.getenv('DB_USER', 'postgres'),
        'password': os.getenv('DB_PASSWORD', ''),
        'database': os.getenv('DB_NAME', 'compliance_db')
    }
    
    # Prompt for password if not set
    if not db_config['password']:
        import getpass
        db_config['password'] = getpass.getpass("Enter PostgreSQL password: ")
    
    # Create database URL
    db_url = f"postgresql://{db_config['user']}:{db_config['password']}@{db_config['host']}:{db_config['port']}/{db_config['database']}"
    
    print(f"📊 Database Configuration:")
    print(f"   Host: {db_config['host']}")
    print(f"   Port: {db_config['port']}")
    print(f"   User: {db_config['user']}")
    print(f"   Database: {db_config['database']}")
    print()
    
    # Setup steps
    steps = [
        ("Create Database", lambda: create_database(db_config)),
        ("Test Connection", lambda: test_connection(db_url)),
        ("Setup Extensions", lambda: setup_extensions(db_url)),
        ("Create Tables", lambda: create_tables(db_url))
    ]
    
    success_count = 0
    for step_name, step_func in steps:
        print(f"🔄 {step_name}...")
        if step_func():
            success_count += 1
        print()
    
    # Summary
    print("=" * 70)
    if success_count == len(steps):
        print("🎉 Database setup completed successfully!")
        print(f"📝 Database URL: {db_url.replace(db_config['password'], '***')}")
        print()
        print("Next steps:")
        print("1. Update your .env file with the database URL")
        print("2. Test the connection from your application")
        print("3. Begin document processing pipeline")
    else:
        print(f"⚠️  Database setup partially completed ({success_count}/{len(steps)} steps)")
        print("Please check the errors above and retry.")

if __name__ == "__main__":
    main()