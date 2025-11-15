# Odoo Module Management - Technical Commands Guide

## 📋 Table of Contents
1. [Configuration Overview](#configuration-overview)
2. [Module Update Commands](#module-update-commands)
3. [Database Management](#database-management)
4. [Service Management](#service-management)
5. [Development Mode](#development-mode)
6. [Troubleshooting](#troubleshooting)

---

## 🔧 Configuration Overview

### Databases & Modules
- **dev-db**: Property Portal - Website & Listings (`real_estate` module)
- **odoo_db**: Estate Manager - CRM & Dashboard (`real_estate_management` module)

### Key Paths
- **Odoo Installation**: `/home/denyse/odoo-19.0`
- **Virtual Environment**: `/home/denyse/odoo-venv`
- **Custom Addons**: `/home/denyse/custom_addons`
- **Configuration File**: `/home/denyse/odoo.conf`
- **Service File**: `/etc/systemd/system/odoo.service`

---

## 🔄 Module Update Commands

### 1. Update Single Module

#### Update Property Portal (real_estate) in dev-db
```bash
cd /home/denyse/odoo-19.0
source /home/denyse/odoo-venv/bin/activate
python3 odoo-bin -c /home/denyse/odoo.conf -d dev-db -u real_estate --stop-after-init
```

#### Update Estate Manager (real_estate_management) in odoo_db
```bash
cd /home/denyse/odoo-19.0
source /home/denyse/odoo-venv/bin/activate
python3 odoo-bin -c /home/denyse/odoo.conf -d odoo_db -u real_estate_management --stop-after-init
```

### 2. Update Multiple Modules
```bash
cd /home/denyse/odoo-19.0
source /home/denyse/odoo-venv/bin/activate
python3 odoo-bin -c /home/denyse/odoo.conf -d odoo_db -u real_estate_management,web,website --stop-after-init
```

### 3. Update All Modules in a Database
```bash
cd /home/denyse/odoo-19.0
source /home/denyse/odoo-venv/bin/activate
python3 odoo-bin -c /home/denyse/odoo.conf -d odoo_db -u all --stop-after-init
```

### 4. Install New Module
```bash
cd /home/denyse/odoo-19.0
source /home/denyse/odoo-venv/bin/activate
python3 odoo-bin -c /home/denyse/odoo.conf -d odoo_db -i module_name --stop-after-init
```

---

## 🗄️ Database Management

### Create New Database
```bash
sudo -u postgres createdb -O odoo database_name
```

### List All Databases
```bash
sudo -u postgres psql -l | grep odoo
```

### Backup Database
```bash
# Create backup directory
mkdir -p ~/odoo_backups

# Backup dev-db
sudo -u postgres pg_dump dev-db > ~/odoo_backups/dev-db_$(date +%Y%m%d_%H%M%S).sql

# Backup odoo_db
sudo -u postgres pg_dump odoo_db > ~/odoo_backups/odoo_db_$(date +%Y%m%d_%H%M%S).sql
```

### Restore Database
```bash
# Create new database
sudo -u postgres createdb -O odoo database_name

# Restore from backup
sudo -u postgres psql database_name < ~/odoo_backups/backup_file.sql
```

---

## �� Service Management

### Check Service Status
```bash
sudo systemctl status odoo
```

### Start Service
```bash
sudo systemctl start odoo
```

### Stop Service
```bash
sudo systemctl stop odoo
```

### Restart Service (After Updates)
```bash
sudo systemctl restart odoo
```

### View Service Logs (Live)
```bash
sudo journalctl -u odoo -f
```

### View Last 50 Service Logs
```bash
sudo journalctl -u odoo -n 50 --no-pager
```

---

## 🛠️ Development Mode

### Run Odoo Manually (Without Service)
```bash
# Stop the service first
sudo systemctl stop odoo

# Run Odoo manually
cd /home/denyse/odoo-19.0
source /home/denyse/odoo-venv/bin/activate
python3 odoo-bin -c /home/denyse/odoo.conf
```

### Clear Assets Cache (After CSS/JS Changes)
```bash
cd /home/denyse/odoo-19.0
source /home/denyse/odoo-venv/bin/activate
python3 odoo-bin -c /home/denyse/odoo.conf -d odoo_db -u web --stop-after-init
```

---

## 🔍 Troubleshooting

### Check if Odoo Process is Running
```bash
ps aux | grep odoo-bin | grep -v grep
```

### Kill All Odoo Processes
```bash
pkill -9 -f "odoo-bin"
```

### Check Port 8069 Status
```bash
lsof -i :8069
```

### View Odoo Logs
```bash
tail -f /home/denyse/odoo-19.0/odoo.log
```

---

## 📝 Common Workflows

### After Modifying Python/XML/Views
```bash
# 1. Update module
cd /home/denyse/odoo-19.0
source /home/denyse/odoo-venv/bin/activate
python3 odoo-bin -c /home/denyse/odoo.conf -d odoo_db -u real_estate_management --stop-after-init

# 2. Restart service
sudo systemctl restart odoo

# 3. Clear browser cache (Ctrl+Shift+R)
```

### After Modifying CSS/JS Assets
```bash
# 1. Update module
cd /home/denyse/odoo-19.0
source /home/denyse/odoo-venv/bin/activate
python3 odoo-bin -c /home/denyse/odoo.conf -d odoo_db -u real_estate_management --stop-after-init

# 2. Clear web assets
python3 odoo-bin -c /home/denyse/odoo.conf -d odoo_db -u web --stop-after-init

# 3. Restart service
sudo systemctl restart odoo

# 4. Clear browser cache (Ctrl+Shift+R or Ctrl+F5)
```

---

## 📚 Quick Reference

### One-Line Module Update + Restart
```bash
cd /home/denyse/odoo-19.0 && source /home/denyse/odoo-venv/bin/activate && python3 odoo-bin -c /home/denyse/odoo.conf -d odoo_db -u real_estate_management --stop-after-init && sudo systemctl restart odoo
```

### Check Everything Status
```bash
echo "=== PostgreSQL ===" && sudo systemctl status postgresql --no-pager | head -3 && echo -e "\n=== Odoo Service ===" && sudo systemctl status odoo --no-pager | head -3 && echo -e "\n=== Databases ===" && sudo -u postgres psql -l | grep -E "dev-db|odoo_db"
```

---

## 💡 Tips

1. **Always backup before major updates**
2. **Use `--stop-after-init`** to prevent service conflicts
3. **Check logs**: `journalctl -u odoo -f` shows real-time issues
4. **Clear browser cache** after CSS/JS changes (Ctrl+Shift+R)
5. **Test in dev-db first** before applying to production

---

Created: November 13, 2025
# redirect_user_odoo_tas
