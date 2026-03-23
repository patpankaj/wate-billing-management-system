import os
import sys
import subprocess
import platform

def run_command(cmd, description):
    print(f"\n🔧 {description}...")
    print(f"   Command: {cmd}")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    
    if result.returncode != 0:
        print(f"   ❌ Failed: {result.stderr}")
        if "Continue anyway?" in input("   Continue? (y/n): ").lower():
            return False
        else:
            sys.exit(1)
    else:
        print(f"   ✅ Success")
        return True

def main():
    print("="*50)
    print("🚀 PRODUCTION DEPLOYMENT - WATER BILLING SYSTEM")
    print("="*50)
    
    # Step 1: Check Python
    print(f"\n[1/8] Checking Python Installation...")
    if not run_command("python --version", "Python version"):
        sys.exit(1)
    
    # Step 2: Create Virtual Environment
    print(f"\n[2/8] Creating Virtual Environment...")
    if not run_command("python -m venv venv", "Create virtual environment"):
        sys.exit(1)
    
    # Step 3: Activate and Install Dependencies
    print(f"\n[3/8] Installing Dependencies...")
    
    # Windows activation
    if platform.system() == "Windows":
        activate_cmd = "venv\\Scripts\\activate"
    else:
        activate_cmd = "source venv/bin/activate"
    
    commands = [
        f"{activate_cmd} && python -m pip install --upgrade pip setuptools wheel",
        f"{activate_cmd} && pip install -r requirements-prod.txt --no-cache-dir",
    ]
    
    for cmd in commands:
        run_command(cmd, "Installing packages")
    
    # Step 4: Database Migrations
    print(f"\n[4/8] Running Database Migrations...")
    run_command(
        f"{activate_cmd} && python manage.py migrate --no-input",
        "Apply database migrations"
    )
    
    # Step 5: Collect Static Files
    print(f"\n[5/8] Collecting Static Files...")
    run_command(
        f"{activate_cmd} && python manage.py collectstatic --no-input --clear",
        "Collect static files"
    )
    
    # Step 6: Create Superuser
    print(f"\n[6/8] Creating Superuser...")
    run_command(
        f"{activate_cmd} && echo \"from django.contrib.auth import get_user_model; User = get_user_model(); User.objects.filter(username='admin').exists() or User.objects.create_superuser('admin', 'admin@example.com', 'Admin@123')\" | python manage.py shell",
        "Create admin user"
    )
    
    # Step 7: Configure Production Settings
    print(f"\n[7/8] Configuring Production Settings...")
    
    # Create production settings file
    prod_settings = """
# Production settings
import os
from .settings import *

DEBUG = False
ALLOWED_HOSTS = ['103.181.200.14', 'localhost', '127.0.0.1']

# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'water_billing',
        'USER': 'postgres',
        'PASSWORD': 'your_password_here',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}

# Static files
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

# Security
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Logging
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file': {
            'level': 'ERROR',
            'class': 'logging.FileHandler',
            'filename': os.path.join(BASE_DIR, 'logs/django_error.log'),
        },
    },
    'loggers': {
        'django': {
            'handlers': ['file'],
            'level': 'ERROR',
            'propagate': True,
        },
    },
}
"""
    
    with open('water_billing_system/settings_prod.py', 'w') as f:
        f.write(prod_settings)
    
    # Step 8: Start Production Server
    print(f"\n[8/8] Starting Production Server...")
    print("\n" + "="*50)
    print("🚀 SERVER STARTUP COMMANDS:")
    print("="*50)
    print("\nOption 1 - Development (for testing):")
    print(f"  {activate_cmd} && python manage.py runserver 103.181.200.14:8000 --settings=water_billing_system.settings_prod")
    
    print("\nOption 2 - Production with Gunicorn:")
    print(f"  {activate_cmd} && gunicorn --bind 103.181.200.14:8000 --workers 4 --threads 2 water_billing_system.wsgi:application")
    
    print("\nOption 3 - As Windows Service:")
    print("""
  Create a batch file 'start_server.bat':
  @echo off
  call venv\\Scripts\\activate
  gunicorn --bind 103.181.200.14:8000 --workers 4 water_billing_system.wsgi:application
  pause
    """)
    
    print("\n" + "="*50)
    print("✅ DEPLOYMENT READY")
    print("="*50)
    print("\n⚠️ IMPORTANT NEXT STEPS:")
    print("1. Configure PostgreSQL database")
    print("2. Set up Nginx/Apache reverse proxy")
    print("3. Configure SSL certificates")
    print("4. Set up firewall rules")
    print("5. Configure backup system")

if __name__ == "__main__":
    main()