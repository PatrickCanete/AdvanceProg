"""
System Checker - Verify all components are working
Run this to diagnose issues
"""

import os
import sys

print("="*60)
print("CLASSROOM RESERVATION SYSTEM - DIAGNOSTIC CHECK")
print("="*60)

# Check 1: Python packages
print("\n1. Checking Python packages...")
try:
    import flask
    print(f"   ✅ Flask installed: v{flask.__version__}")
except ImportError:
    print("   ❌ Flask not installed")
    print("   Fix: pip install flask")

try:
    import psycopg2
    print(f"   ✅ psycopg2 installed")
except ImportError:
    print("   ❌ psycopg2 not installed")
    print("   Fix: pip install psycopg2-binary")

try:
    from werkzeug.security import generate_password_hash
    print(f"   ✅ Werkzeug installed")
except ImportError:
    print("   ❌ Werkzeug not installed")
    print("   Fix: pip install werkzeug")

# Check 2: File structure
print("\n2. Checking file structure...")
files_to_check = [
    'app.py',
    'templates/base.html',
    'templates/login.html',
    'templates/register.html',
    'templates/dashboard.html',
    'templates/classrooms.html',
    'templates/reserve.html',
    'templates/my_reservations.html'
]

for file in files_to_check:
    if os.path.exists(file):
        print(f"   ✅ {file}")
    else:
        print(f"   ❌ {file} - MISSING!")

# Check 3: Database connection
print("\n3. Testing database connection...")
try:
    import psycopg2
    
    # Try to connect
    conn = psycopg2.connect(
        dbname='classroom_db',
        user='postgres',
        password='postgres',  # Change this to your password
        host='localhost',
        port='5432'
    )
    
    print("   ✅ Database connection successful")
    
    # Check tables
    cur = conn.cursor()
    
    cur.execute("SELECT COUNT(*) FROM users")
    user_count = cur.fetchone()[0]
    print(f"   ✅ Users table: {user_count} users")
    
    cur.execute("SELECT COUNT(*) FROM classrooms")
    classroom_count = cur.fetchone()[0]
    print(f"   ✅ Classrooms table: {classroom_count} classrooms")
    
    if classroom_count == 0:
        print("   ⚠️  WARNING: No classrooms in database!")
        print("   This is why pages appear empty.")
    
    cur.execute("SELECT COUNT(*) FROM reservations")
    reservation_count = cur.fetchone()[0]
    print(f"   ✅ Reservations table: {reservation_count} reservations")
    
    cur.close()
    conn.close()
    
except psycopg2.OperationalError as e:
    print(f"   ❌ Database connection failed")
    print(f"   Error: {e}")
    print("   Fix: Update password in app.py and this script")
except Exception as e:
    print(f"   ❌ Database error: {e}")

# Check 4: Templates folder
print("\n4. Checking templates folder...")
if os.path.exists('templates'):
    template_files = os.listdir('templates')
    print(f"   ✅ Templates folder exists")
    print(f"   Found {len(template_files)} template files")
    if len(template_files) < 8:
        print("   ⚠️  WARNING: Some template files may be missing")
else:
    print("   ❌ Templates folder NOT FOUND!")
    print("   Fix: Create 'templates' folder and add all HTML files")

print("\n" + "="*60)
print("DIAGNOSIS COMPLETE")
print("="*60)

print("\nCOMMON ISSUES AND FIXES:")
print("\n1. White screen when clicking pages:")
print("   - Missing template files in 'templates/' folder")
print("   - Database connection error")
print("   - Python package not installed")

print("\n2. Empty pages (no data shown):")
print("   - No classrooms in database")
print("   - Run: python add_sample_data.py (if you created it)")
print("   - Or manually add classrooms as admin")

print("\n3. Database connection failed:")
print("   - Wrong password in app.py")
print("   - PostgreSQL not running")
print("   - Database 'classroom_db' doesn't exist")

print("\n" + "="*60)