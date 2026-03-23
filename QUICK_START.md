# 🚀 QUICK START GUIDE

**Get your Water Billing System running in 3 simple steps!**

---

## ⚡ Step 1: Install Python

**If Python is already installed, skip to Step 2.**

1. Download Python from: https://www.python.org/downloads/
2. Run the installer
3. ✅ **VERY IMPORTANT:** Check the box "Add Python to PATH"
4. Click "Install Now"
5. Wait for installation to complete

**To verify Python is installed:**
- Open Command Prompt (search "cmd" in Start Menu)
- Type: `python --version`
- You should see something like: `Python 3.11.0`

---

## ⚡ Step 2: Run the Server

1. **Locate the folder** where you extracted this package
2. **Find the file** named `run_server.bat`
3. **Double-click** `run_server.bat`

A black window will appear and automatically:
- ✅ Check Python installation
- ✅ Install required software packages
- ✅ Set up the database
- ✅ Start the web server

**Wait until you see:**
```
✅ SERVER IS RUNNING!
🌐 Access Link: http://103.181.200.14:8000
```

⚠️ **Do NOT close the black window!** Minimize it to keep the server running.

---

## ⚡ Step 3: Open the Website

**On this computer:**
- Open your web browser (Chrome, Edge, Firefox)
- Go to: **http://localhost:8000** or **http://103.181.200.14:8000**

**From other computers on the network:**
- Open web browser
- Go to: **http://103.181.200.14:8000**

---

## 🔑 Login Credentials

**Admin Account:**
```
Username: admin
Password: admin123
```

**⚠️ IMPORTANT:** Change the password after first login!

---

## ❓ Troubleshooting

### Problem: Black window closes immediately

**Solution:**
- You didn't install Python correctly
- Re-install Python and make sure to check "Add Python to PATH"

### Problem: Can't access from other computers

**Solution:**
1. Make sure the server computer firewall allows port 8000
2. Verify both computers are on the same network
3. Check that the server IP is 103.181.200.14 (run `ipconfig` in cmd)

### Problem: "Port already in use" error

**Solution:**
- Another program is using port 8000
- Close the other instance or restart your computer

### Problem: Database connection error

**Solution:**
- Check your internet connection (Supabase requires internet)
- Verify the `.env` file has correct database credentials

---

## 📊 Next Steps

Once logged in:

1. **Update System Info** - Set your organization details
2. **Add Categories** - Create client categories (Residential, Commercial, etc.)
3. **Add Clients** - Register water consumers
4. **Add Meters** - Link meters to clients
5. **Record Usage** - Enter meter readings
6. **Generate Bills** - Create bills based on usage

📖 **For detailed instructions, see [USER_MANUAL.md](USER_MANUAL.md)**

---

## 🛑 How to Stop the Server

1. Go to the black window (Command Prompt)
2. Press `Ctrl + C`
3. The server will stop

To start again, just double-click `run_server.bat` again!

---

## ✅ That's It!

You're all set! If you need more help, check:
- **[DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)** - Detailed deployment instructions
- **[USER_MANUAL.md](USER_MANUAL.md)** - How to use the application
- **[README.md](README.md)** - Complete package information

---

**Need Help?** Check the logs folder for error details: `logs/error.log`
