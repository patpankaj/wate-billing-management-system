# 📖 USER MANUAL

**Water Billing Management System - User Guide**

---

## 📋 Table of Contents

1. [Getting Started](#getting-started)
2. [Dashboard Overview](#dashboard-overview)
3. [User Management](#user-management)
4. [Client Management](#client-management)
5. [Category Management](#category-management)
6. [Meter Management](#meter-management)
7. [Billing Operations](#billing-operations)
8. [Reports](#reports)
9. [System Settings](#system-settings)
10. [Frequently Asked Questions](#frequently-asked questions)

---

## 🚀 Getting Started

### First Time Login

1. **Open your web browser** (Chrome, Edge, or Firefox)
2. **Navigate to:** http://103.181.200.14:8000
3. **Login with default credentials:**
   - Username: `admin`
   - Password: `admin123`

4. **⚠️ IMPORTANT:** Change your password immediately!
   - Click on your username (top-right)
   - Select "Change Password"
   - Enter a strong password

### User Roles

The system has three main user types:

- **👑 Admin** - Full system access, manage users, billing, reports
- **👔 Staff** - Manage meters, clients, generate bills
- **👤 Client** - View their own meter data, bills, make payments

---

## 📊 Dashboard Overview

The dashboard is the first page you see after login.

### Admin Dashboard

Shows:
- **Total Clients** - Number of registered water consumers
- **Active Meters** - Meters currently in use
- **Pending Bills** - Unpaid bills count
- **Revenue This Month** - Total collections
- **Recent Transactions** - Latest payments
- **Usage Statistics** - Water consumption graphs

### Client Dashboard

Shows:
- **Current Bill** - Amount due
- **Last Payment** - Most recent payment
- **Water Usage** - Consumption graph
- **Meter Reading** - Current meter status

---

## 👥 User Management

**(Admin Only)**

### Adding a New User

1. **Navigate:** Click "Users" in the navigation menu
2. **Click:** "Add New User" button
3. **Fill in details:**
   - Username (unique, no spaces)
   - Email address
   - Password (strong password)
   - User Type (Admin/Staff/Client)
   - Client Category (if Client type)
4. **Click:** "Save"

### Editing a User

1. Go to **Users** list
2. Click the **Edit** icon next to the user
3. Modify the details
4. Click **Update**

### Deleting a User

1. Go to **Users** list
2. Click the **Delete** icon
3. **Confirm** deletion

⚠️ **Warning:** Deleting a user cannot be undone!

---

## 👨‍👩‍👧‍👦 Client Management

### Adding a New Client

1. **Navigate:** Click "Clients" in the menu
2. **Click:** "Add New Client" button
3. **Enter client information:**
   - Client Name
   - Phone Number
   - Email
   - Address
   - Category (Residential/Commercial/Industrial)
   - Registration Date
4. **Click:** "Create Client"

### Viewing Client Details

1. Go to **Clients** list
2. Click on a client's **name**
3. View details:
   - Personal information
   - Associated meters
   - Billing history
   - Payment history

### Editing Client Information

1. Open client details page
2. Click **"Edit Client"** button
3. Modify information
4. Click **"Update"**

### Viewing Client Billing History

1. Open client details
2. Scroll to **"Billing History"** section
3. View all past bills, payments, and outstanding amounts

---

## 🏷️ Category Management

Categories define pricing tiers for different client types.

### Creating a Category

1. **Navigate:** Click "Categories" in the menu
2. **Click:** "Add Category"
3. **Enter:**
   - Category Name (e.g., "Residential", "Commercial")
   - Description
   - Base Rate (₹ per cubic meter)
   - Minimum Charge
4. **Click:** "Save"

### Pricing Tiers

Set different rates based on usage slabs:

**Example:**
- 0-10 cubic meters: ₹5 per unit
- 11-50 cubic meters: ₹8 per unit
- 51+ cubic meters: ₹12 per unit

To set tiers:
1. Edit a category
2. Add pricing tier rules
3. Save changes

---

## 🔧 Meter Management

### Adding a New Meter

1. **Navigate:** Click "Meters" in the menu
2. **Click:** "Add Meter"
3. **Enter meter details:**
   - Meter ID/Serial Number (unique)
   - Client (select from dropdown)
   - Installation Date
   - Initial Reading
   - Meter Type (if applicable)
4. **Click:** "Create Meter"

### Recording Meter Reading

1. Go to **Meters** list
2. Find the meter
3. Click **"Add Reading"**
4. Enter:
   - Current Reading (in cubic meters)
   - Reading Date
   - Notes (optional)
5. Click **"Save Reading"**

The system will automatically:
- Calculate consumption (current reading - previous reading)
- Calculate bill amount based on pricing tier
- Update client's balance

### Viewing Meter History

1. Open meter details
2. View **"Reading History"** section
3. See all past readings, consumption, and bills generated

---

## 💰 Billing Operations

### Automatic Bill Generation

Bills are generated automatically when you record a new meter reading.

### Manual Bill Generation

1. **Navigate:** Click "Billing" in the menu
2. **Click:** "Generate Bill"
3. **Select:**
   - Client
   - Meter
   - Billing Period
4. System calculates:
   - Consumption = Current Reading - Previous Reading
   - Amount = Consumption × Price per Tier
5. **Click:** "Generate Bill"

### Viewing Bills

1. Go to **Billing** menu
2. View all bills with status:
   - 🟢 **Paid** - Payment received
   - 🟡 **Pending** - Awaiting payment
   - 🔴 **Overdue** - Past due date

### Recording Payment

1. Open a bill
2. Click **"Record Payment"**
3. Enter:
   - Payment Amount
   - Payment Method (Cash/Online/Cheque)
   - Payment Date
   - Transaction Reference (if applicable)
4. Click **"Save Payment"**

Bill status will update to "Paid"

### Sending Bill to Client

1. Open bill details
2. Click **"Send Bill"** or **"Download PDF"**
3. Email or print the bill

---

## 📈 Reports

### Monthly Report

Shows total consumption and revenue for the month.

1. **Navigate:** Click "Reports" → "Monthly Report"
2. **Select:**
   - Month
   - Year
3. **View:**
   - Total clients served
   - Total water consumed
   - Total bills generated
   - Total revenue collected
4. **Click:** "Download PDF" to save report

### Client-wise Report

1. **Navigate:** "Reports" → "Client Report"
2. **Select:** Client from dropdown
3. **Select:** Date range
4. **View:**
   - Usage history
   - Payment history
   - Outstanding balance
5. **Download** as PDF

### Meter Report

1. **Navigate:** "Reports" → "Meter Report"
2. **Select:** Meter
3. **View:**
   - Reading history
   - Consumption trends
   - Billing history
4. **Download** as PDF

---

## ⚙️ System Settings

### Updating Organization Info

1. **Navigate:** Click "Settings" or "System Info"
2. **Update:**
   - Organization Name
   - Address
   - Phone Number
   - Email
   - Logo (upload image)
   - Tax ID / Registration Number
3. **Click:** "Save"

This information appears on all bills and reports.

### Changing Your Password

1. Click your **username** (top-right corner)
2. Select **"Profile"**
3. Click **"Change Password"**
4. Enter:
   - Current Password
   - New Password
   - Confirm New Password
5. Click **"Update Password"**

### Email Configuration

**(Admin only)**

To enable email notifications:
1. Edit `.env` file
2. Update:
   ```
   EMAIL_HOST=smtp.gmail.com
   EMAIL_PORT=587
   EMAIL_HOST_USER=your-email@gmail.com
   EMAIL_HOST_PASSWORD=your-app-password
   ```
3. Restart the server

---

## ❓ Frequently Asked Questions

### Q: How often should I record meter readings?

**A:** Typically monthly. However, you can record readings as frequently as needed (weekly, bi-weekly, etc.)

### Q: Can I edit a meter reading after it's entered?

**A:** Yes, administrators can edit readings. Go to Meter → Reading History → Edit.

### Q: What happens if I delete a client?

**A:** Deleting a client will remove their record and associated meters. Bills will be retained for accounting purposes. **Use with caution!**

### Q: How do I handle partial payments?

**A:** Record the partial payment amount. The system will update the outstanding balance. You can record multiple payments against one bill.

### Q: Can clients view their own bills online?

**A:** Yes! Clients can log in with their credentials and view:
- Current and past bills
- Payment history
- Water consumption graphs
- Meter readings

### Q: How do I export data to Excel?

**A:** Currently, use the PDF export feature. For Excel, contact your system administrator.

### Q: What if a meter is replaced?

**A:** Create a new meter record with the new meter ID and link it to the same client. Mark the old meter as inactive.

### Q: How do I calculate bills for tiered pricing?

**A:** The system automatically calculates based on the pricing tiers you've set in Categories. For example:
- First 10 units at ₹5 = ₹50
- Next 15 units at ₹8 = ₹120
- Total consumption 25 units = ₹170

### Q: Can I backdate a bill?

**A:** Yes, when generating a bill, you can specify the billing period start and end dates.

### Q: How do I handle multiple meters for one client?

**A:** Simply add multiple meters and link them all to the same client. Each meter will have separate readings and bills.

---

## 🆘 Getting Help

### Error Messages

If you see an error:
1. Note the error message
2. Check the date and time
3. Contact your system administrator with:
   - What you were trying to do
   - The exact error message
   - Screenshot (if possible)

### Support

For technical support:
- Check the **DEPLOYMENT_GUIDE.md** for technical issues
- Check server logs in `logs/error.log`
- Contact your IT department or system administrator

---

## 🎓 Tips & Best Practices

1. **Regular Readings** - Record meter readings on a consistent schedule
2. **Backup Data** - Administrator should backup the database regularly
3. **Strong Passwords** - Use complex passwords for all accounts
4. **Review Reports** - Check monthly reports for anomalies
5. **Client Communication** - Send bills promptly via email or print
6. **Update Contact Info** - Keep client phone and email updated
7. **Monitor Outstanding Bills** - Follow up on overdue payments
8. **Train Users** - Ensure staff knows how to use the system
9. **Document Changes** - Keep notes on pricing or policy changes
10. **Test Features** - Practice on test data before going live

---

**Version:** 1.0.0  
**Last Updated:** February 2026  
**For:** Water Billing Management System
