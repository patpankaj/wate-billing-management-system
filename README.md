# 💧 Water Billing Management System (WBMS)

**Complete Production-Ready Web Application**

## 🎯 Quick Overview

This is a comprehensive Water Billing Management System designed for municipalities, housing societies, and water utilities to manage water meters, track consumption, generate bills, and accept payments.

## 📋 Key Features

- **Smart Meter Management** - Track water meters and consumption in real-time
- **Automated Billing** - Calculate bills based on usage tiers and categories
- **Client Management** - Manage residential, commercial, and industrial clients
- **Dashboard & Reports** - Visual analytics and downloadable PDF reports
- **Multi-tier Pricing** - Flexible pricing based on usage slabs
- **Role-based Access** - Admin, Staff, and Client user roles
- **Payment Tracking** - Record and manage payment transactions
- **Supabase Integration** - Cloud database with automatic sync

## 🚀 Quick Start - 3 Steps

1. **Install Python 3.10+** (if not installed)
2. **Double-click `run_server.bat`**
3. **Open browser to http://103.181.200.14:8000**

That's it! The script handles everything else automatically.

## 📚 Documentation

- **[QUICK_START.md](QUICK_START.md)** - Simple 3-step setup guide
- **[DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)** - Detailed deployment instructions
- **[USER_MANUAL.md](USER_MANUAL.md)** - How to use the web application

## 🔑 Default Credentials

**Admin Account:**
- Username: `admin`
- Password: `admin123`

⚠️ **Important:** Change the admin password immediately after first login!

## 💻 System Requirements

- **Operating System:** Windows 10/11 or Windows Server 2016+
- **Python:** Version 3.10 or higher
- **RAM:** Minimum 2GB, Recommended 4GB+
- **Disk Space:** 500MB free space
- **Internet:** Required for Supabase database connection

## 🌐 Access URLs

**On the Server Computer:**
```
http://localhost:8000
http://127.0.0.1:8000
```

**From Other Computers (Network Access):**
```
http://103.181.200.14:8000
```

## 📦 Package Contents

```
wbms/
├── run_server.bat          # One-click deployment script
├── README.md               # This file
├── DEPLOYMENT_GUIDE.md     # Detailed setup guide
├── QUICK_START.md          # Simple setup guide
├── USER_MANUAL.md          # Application user guide
├── requirements.txt        # Python dependencies
├── .env                    # Configuration file
├── manage.py               # Django management
├── gunicorn.conf.py        # Server configuration
├── accounts/               # User management app
├── api/                    # REST API app
├── billing/                # Billing management app
├── categories/             # Client categories app
├── clients/                # Client management app
├── dashboard/              # Dashboard app
├── metering/               # Meter & usage tracking app
├── water_billing_system/   # Main project settings
├── templates/              # HTML templates
├── static/                 # CSS, JS, images
└── logs/                   # Server logs folder
```

## 🛠️ Technology Stack

- **Backend:** Django 5.0.1 (Python Web Framework)
- **Database:** PostgreSQL (via Supabase)
- **API:** Django REST Framework
- **Real-time:** Django Channels + WebSockets
- **Task Queue:** Celery + Redis
- **PDF Generation:** ReportLab
- **Authentication:** JWT + Session-based

## 🔧 Manual Installation (Advanced)

If you prefer manual setup instead of using `run_server.bat`:

1. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run database migrations:
   ```bash
   python manage.py migrate
   ```

3. Collect static files:
   ```bash
   python manage.py collectstatic --noinput
   ```

4. Start the server:
   ```bash
   python manage.py runserver 103.181.200.14:8000
   ```

## ⚙️ Configuration

All configuration is in the `.env` file. Key settings:

- `DEBUG=False` - Production mode (set to True only for debugging)
- `ALLOWED_HOSTS` - IPs that can access the server
- `DB_HOST`, `DB_NAME`, etc. - Database credentials
- `SUPABASE_URL`, `SUPABASE_ANON_KEY` - Supabase configuration

## 📞 Support

For issues or questions:
1. Check the **DEPLOYMENT_GUIDE.md** troubleshooting section
2. Review the **USER_MANUAL.md** for application usage
3. Check server logs in the `logs/` folder

## 📝 License

Proprietary - All rights reserved

---

**Version:** 1.0.0  
**Last Updated:** February 2026
