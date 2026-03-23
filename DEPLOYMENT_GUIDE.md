# 📘 DEPLOYMENT GUIDE

**Complete guide for deploying the Water Billing Management System on Windows Server**

---

## 📋 Table of Contents

1. [System Requirements](#system-requirements)
2. [Pre-Installation Checklist](#pre-installation-checklist)
3. [Installation Steps](#installation-steps)
4. [Configuration](#configuration)
5. [Running the Server](#running-the-server)
6. [Network Access Setup](#network-access-setup)
7. [Security Configuration](#security-configuration)
8. [Troubleshooting](#troubleshooting)
9. [Maintenance](#maintenance)

---

## 💻 System Requirements

### Minimum Requirements
- **OS:** Windows 10/11 or Windows Server 2016+
- **CPU:** 2 cores, 2.0 GHz
- **RAM:** 2 GB
- **Storage:** 500 MB free space
- **Network:** Stable internet connection (for Supabase)

### Recommended Requirements
- **OS:** Windows Server 2019/2022
- **CPU:** 4 cores, 2.5 GHz+
- **RAM:** 4 GB+
- **Storage:** 2 GB free space
- **Network:** 10 Mbps+ internet connection

### Software Requirements
- **Python:** 3.10 or higher (3.11+ recommended)
- **pip:** Latest version (comes with Python)
- **Internet Access:** Required for initial setup and Supabase connection

---

## ✅ Pre-Installation Checklist

Before starting, ensure:

- [ ] You have administrator access to the Windows server
- [ ] Python 3.10+ is installed (or you have permission to install it)
- [ ] Port 8000 is available (not used by another application)
- [ ] Internet connection is stable
- [ ] You have the Supabase database credentials (already in `.env`)
- [ ] Firewall rules allow incoming connections on port 8000 (if network access needed)

---

## 🔧 Installation Steps

### Step 1: Install Python

1. **Download Python 3.11 or higher:**
   - Go to https://www.python.org/downloads/
   - Download the Windows installer (64-bit recommended)

2. **Run the installer:**
   - ✅ **CRITICAL:** Check "Add Python to PATH"
   - ✅ **CRITICAL:** Check "Install pip"
   - Click "Install Now"

3. **Verify installation:**
   ```cmd
   python --version
   pip --version
   ```
   
   Expected output:
   ```
   Python 3.11.x
   pip 23.x.x from ...
   ```

### Step 2: Extract the Package

1. Locate `WBMS_Deployment_Package.zip`
2. Right-click → Extract All
3. Choose a location (e.g., `C:\WaterBilling\`)
4. Extract the contents

### Step 3: Review Configuration

1. Navigate to the extracted folder
2. Open `.env` file in Notepad
3. Verify the following settings:

```env
DEBUG=False
ALLOWED_HOSTS=103.181.200.14,localhost,127.0.0.1

# Supabase Database
DB_NAME=postgres
DB_USER=postgres.sedjytwnxfynqmisnksc
DB_PASSWORD=Ankurtech@123
DB_HOST=aws-0-ap-south-1.pooler.supabase.com
DB_PORT=5432

SUPABASE_URL=https://sedjytwnxfynqmisnksc.supabase.co
SUPABASE_ANON_KEY=eyJhbGci...
```

**Note:** These credentials are already configured. Only modify if instructed.

### Step 4: Run Deployment Script

1. **Locate** `run_server.bat` in the extracted folder
2. **Right-click** → Run as Administrator (recommended)
3. **Wait** for the automated setup to complete

The script will:
- ✅ Verify Python installation
- ✅ Create a virtual environment (optional, but clean)
- ✅ Install all dependencies from `requirements.txt`
- ✅ Run database migrations
- ✅ Collect static files
- ✅ Start the Django development server

### Step 5: Verify Installation

When you see this message, the server is ready:
```
✅ SERVER IS RUNNING!
🌐 Access Link: http://103.181.200.14:8000
```

---

## ⚙️ Configuration

### Environment Variables (.env)

Key configuration options in the `.env` file:

#### Debug Mode
```env
DEBUG=False  # Set to True only for troubleshooting
```

#### Allowed Hosts
```env
ALLOWED_HOSTS=103.181.200.14,localhost,127.0.0.1,0.0.0.0
```
Add your server's IP address to this comma-separated list.

#### Database Settings
```env
USE_POSTGRESQL=True
DB_NAME=postgres
DB_USER=postgres.sedjytwnxfynqmisnksc
DB_PASSWORD=Ankurtech@123
DB_HOST=aws-0-ap-south-1.pooler.supabase.com
DB_PORT=5432
```

#### Security Settings
```env
SECRET_KEY=your-secret-key-change-this-in-production
SESSION_COOKIE_AGE=3600  # 1 hour in seconds
```

**⚠️ IMPORTANT:** Generate a new `SECRET_KEY` for production!

To generate a new secret key:
```python
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

---

## 🚀 Running the Server

### Automatic (Recommended)

Simply double-click `run_server.bat`. The server will:
- Start automatically on http://103.181.200.14:8000
- Display status messages
- Keep running until you close the window or press Ctrl+C

### Manual Start

If you prefer manual control:

```cmd
cd C:\WaterBilling\wbms
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py runserver 103.181.200.14:8000
```

### Running as a Windows Service (Advanced)

For production, consider running as a Windows Service:

1. Install NSSM (Non-Sucking Service Manager):
   - Download from https://nssm.cc/download
   
2. Install the service:
   ```cmd
   nssm install WaterBillingService "C:\Python311\python.exe" "C:\WaterBilling\wbms\manage.py runserver 103.181.200.14:8000"
   ```

3. Start the service:
   ```cmd
   nssm start WaterBillingService
   ```

---

## 🌐 Network Access Setup

### Windows Firewall Configuration

To allow access from other computers:

1. **Open Windows Firewall:**
   - Control Panel → System and Security → Windows Defender Firewall
   - Click "Advanced settings"

2. **Create Inbound Rule:**
   - Right-click "Inbound Rules" → "New Rule"
   - Rule Type: Port
   - Protocol: TCP
   - Specific local ports: 8000
   - Action: Allow the connection
   - Profile: Check all (Domain, Private, Public)
   - Name: "Water Billing System - Port 8000"

3. **Test from another computer:**
   ```
   http://103.181.200.14:8000
   ```

### Router Configuration (if needed)

If accessing from outside the local network:

1. Log into your router admin panel
2. Set up Port Forwarding:
   - External Port: 8000
   - Internal IP: 103.181.200.14
   - Internal Port: 8000
   - Protocol: TCP

---

## 🔒 Security Configuration

### Change Default Credentials

**Immediately after first deployment:**

1. Log in with admin/admin123
2. Go to Profile → Change Password
3. Set a strong password (12+ characters, mixed case, numbers, symbols)

### SSL/HTTPS Setup (Recommended for Production)

For secure HTTPS access:

1. Obtain an SSL certificate (Let's Encrypt, CloudFlare, etc.)
2. Set up a reverse proxy (nginx, Apache, IIS)
3. Update `.env`:
   ```env
   SECURE_SSL_REDIRECT=True
   SESSION_COOKIE_SECURE=True
   CSRF_COOKIE_SECURE=True
   ```

### Database Security

- Keep database credentials secure
- Never commit `.env` to version control
- Regularly backup the Supabase database
- Use strong passwords

---

## 🔧 Troubleshooting

### Issue: "Python not found"

**Solution:**
```cmd
# Reinstall Python and ensure "Add to PATH" is checked
# Or add Python manually to PATH:
# Control Panel → System → Advanced → Environment Variables
# Add: C:\Python311 and C:\Python311\Scripts to PATH
```

### Issue: "Port 8000 already in use"

**Solution:**
```cmd
# Find process using port 8000
netstat -ano | findstr :8000

# Kill the process (replace PID with actual process ID)
taskkill /PID <PID> /F

# Or use a different port in run_server.bat:
python manage.py runserver 103.181.200.14:8080
```

### Issue: "Database connection failed"

**Solution:**
1. Check internet connection
2. Verify Supabase credentials in `.env`
3. Test connection:
   ```cmd
   ping aws-0-ap-south-1.pooler.supabase.com
   ```
4. Check firewall isn't blocking outbound connections

### Issue: "Module not found" errors

**Solution:**
```cmd
# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

### Issue: Can't access from other computers

**Solution:**
1. Verify server is running: `http://localhost:8000`
2. Check Windows Firewall allows port 8000
3. Verify ALLOWED_HOSTS in `.env` includes the server IP
4. Ensure both computers are on same network
5. Test with `ping 103.181.200.14` from client computer

### Issue: Static files not loading (CSS/JS broken)

**Solution:**
```cmd
python manage.py collectstatic --clear --noinput
```

### Viewing Logs

Check error logs:
```cmd
# Server logs
type logs\error.log

# Access logs
type logs\access.log
```

---

## 🔄 Maintenance

### Regular Backups

**Database Backup (Supabase):**
- Use Supabase dashboard to export database
- Or use pg_dump:
  ```cmd
  pg_dump -h aws-0-ap-south-1.pooler.supabase.com -U postgres.sedjytwnxfynqmisnksc -d postgres > backup.sql
  ```

**File System Backup:**
- Backup the entire `wbms` folder
- Especially important: `.env` file

### Updates

To update the application:
1. Stop the server (Ctrl+C)
2. Backup current installation
3. Replace files with new version
4. Run migrations:
   ```cmd
   python manage.py migrate
   python manage.py collectstatic --noinput
   ```
5. Restart the server

### Monitoring

Monitor server health:
- Check `logs/error.log` for errors
- Monitor CPU/RAM usage (Task Manager)
- Check database connection status
- Review access logs for suspicious activity

### Performance Optimization

For better performance:
1. Use Gunicorn instead of development server:
   ```cmd
   gunicorn water_billing_system.wsgi:application --bind 103.181.200.14:8000 --workers 4
   ```
2. Set up Redis for caching
3. Enable database connection pooling
4. Use a CDN for static files

---

## 📞 Support & Help

### Log Files
- **Error Log:** `logs/error.log`
- **Access Log:** `logs/access.log`

### Common Commands

```cmd
# Check Python version
python --version

# List installed packages
pip list

# Run migrations
python manage.py migrate

# Create admin user
python manage.py createsuperuser

# Collect static files
python manage.py collectstatic

# Check for issues
python manage.py check
```

---

## 📝 Production Deployment Best Practices

1. **Use a production-grade server** (Gunicorn, uWSGI)
2. **Set up a reverse proxy** (nginx, Apache)
3. **Enable HTTPS** with valid SSL certificate
4. **Change SECRET_KEY** to a unique value
5. **Set DEBUG=False** in production
6. **Regular backups** of database and files
7. **Monitor logs** regularly
8. **Update dependencies** periodically
9. **Use environment-specific .env files**
10. **Document any custom changes**

---

**Version:** 1.0.0  
**Last Updated:** February 2026  
**Platform:** Windows Server
