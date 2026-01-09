# Docker Setup Reference Card

Print this or keep it handy during setup.

---

## 🚀 QUICK START (Copy & Paste)

### Windows PowerShell
```bash
# Navigate to project
cd C:\Development\django_file_migrator

# Run startup script
.\docker-start.ps1

# When prompted, create admin user
docker-compose exec web python manage.py createsuperuser

# Open browser
Start-Process http://localhost:8000/admin/
```

### Linux/Mac Bash
```bash
# Navigate to project
cd ~/django_file_migrator

# Make script executable
chmod +x docker-start.sh

# Run startup script
./docker-start.sh

# When prompted, create admin user
docker-compose exec web python manage.py createsuperuser

# Open browser
open http://localhost:8000/admin/
```

---

## 📋 BEFORE YOU START

- [ ] Docker Desktop installed
- [ ] Docker is running (can see Docker icon in system tray)
- [ ] Project cloned/extracted to your machine
- [ ] Terminal/PowerShell open in project directory

---

## 🔑 ENCRYPTION KEY (IMPORTANT!)

### Option 1: Generate with Django (Recommended)
```bash
docker-compose exec web python manage.py generate_encryption_key
```
Copy the output: `fernet_key=...`

### Option 2: For Development (Quick)
```bash
ENCRYPTION_KEY="dev-key-change-later-12345"
```

### Update docker-compose.yml
Open `docker-compose.yml` and find:
```yaml
services:
  web:
    environment:
      ENCRYPTION_KEY: "dev-encryption-key-change-in-production"
```

Replace with your generated key:
```yaml
      ENCRYPTION_KEY: "fernet_key=..."
```

Do the same for `worker:` service section.

---

## ✅ STARTUP CHECKLIST

```
☐ 1. Open terminal/PowerShell
☐ 2. Navigate to project: cd django_file_migrator
☐ 3. Generate encryption key (see above)
☐ 4. Update ENCRYPTION_KEY in docker-compose.yml
☐ 5. Run: docker-compose up -d
☐ 6. Wait 5-10 seconds for services to start
☐ 7. Run: docker-compose exec web python manage.py createsuperuser
☐ 8. Open: http://localhost:8000/admin/
☐ 9. Login with credentials from step 7
☐ 10. Configure Dropbox & SharePoint connections
```

---

## 🏥 HEALTH CHECK

### Check Services
```bash
docker-compose ps
```

Should show:
```
NAME                      STATUS
django-migrator-web       Up (healthy)
django-migrator-worker    Up
```

### Check Logs
```bash
docker-compose logs -f
```

Look for:
- ✅ "Starting development server at..."
- ✅ "QCluster-1 started"
- ✅ No ERROR messages

### Test Web Server
```bash
curl http://localhost:8000/admin/login/
```

Should return HTML (200 OK)

---

## 🛠️ MOST COMMON COMMANDS

### Start/Stop
```bash
docker-compose up -d        # Start
docker-compose down         # Stop
docker-compose restart      # Restart
```

### Logs
```bash
docker-compose logs -f      # All logs, follow new
docker-compose logs -f web  # Web service only
```

### Admin
```bash
docker-compose exec web python manage.py createsuperuser
docker-compose exec web python manage.py changepassword admin
```

### Database
```bash
docker-compose exec web python manage.py shell
```

Then in Python shell:
```python
from migration.models import Customer
Customer.objects.all()
```

---

## ⚠️ COMMON ISSUES & FIXES

### Issue: Port 8000 already in use
**Fix**: Edit docker-compose.yml, change `"8000:8000"` to `"8001:8000"`
Then access http://localhost:8001

### Issue: Services won't start
**Fix**: 
```bash
docker-compose logs          # See error messages
docker-compose build         # Rebuild
docker-compose up -d         # Try again
```

### Issue: "Can't find docker"
**Fix**: 
- Windows: Restart Docker Desktop
- Mac/Linux: `docker --version` to verify installed

### Issue: ENCRYPTION_KEY not set
**Fix**: Add ENCRYPTION_KEY to both `web:` and `worker:` sections in docker-compose.yml

---

## 📊 EXPECTED PERFORMANCE

| Metric | Value |
|--------|-------|
| Startup time | 5-10 seconds |
| Memory (running) | 200-250MB |
| Disk (app) | 600MB |
| Disk (database) | 5-50MB |
| Tasks/second | 1-10 |

---

## 🔐 SECURITY NOTES

### Development (Current)
✅ Perfect for local testing
⚠️ Don't expose to internet

### Production Upgrade
When deployed to server:
- Change DEBUG=False
- Generate strong SECRET_KEY
- Use HTTPS
- Change database to PostgreSQL
- Add firewall rules

---

## 📚 DOCUMENTATION

| Need | File |
|------|------|
| Quick overview | DOCKER_DEPLOYMENT_SUMMARY.md |
| Setup encryption | DOCKER_ENV_SETUP.md |
| All commands | DOCKER_DEPLOYMENT.md |
| Low-resource tips | LOW_RESOURCE_GUIDE.md |
| First migration | WORKFLOW.md |

---

## 🎯 NEXT STEPS (After Docker is Running)

1. **Access http://localhost:8000/admin/**
2. **Login with admin credentials**
3. **Click "Create New Migration"**
4. **Follow WORKFLOW.md for first migration**

---

## 📞 QUICK TROUBLESHOOTING

| Problem | Command to Debug |
|---------|------------------|
| Services won't start | `docker-compose logs` |
| Can't access web | `curl http://localhost:8000/` |
| Worker not running | `docker-compose ps` |
| Check memory | `docker stats` |
| Database issues | `docker-compose exec web python manage.py shell` |

---

## ⏱️ ESTIMATED TIME

| Task | Time |
|------|------|
| Setup Docker | 2-3 min |
| Generate encryption key | 1 min |
| Start services | 1-2 min |
| Create admin user | 1 min |
| Access dashboard | 1 min |
| **Total** | **~10 min** |

---

## 🆘 HELP

Getting stuck? Check these files in order:

1. DOCKER_ENV_SETUP.md (encryption key issues)
2. DOCKER_DEPLOYMENT_SUMMARY.md (overview)
3. DOCKER_DEPLOYMENT.md (detailed troubleshooting)
4. QUICKSTART.md (general installation)

---

## 🎉 SUCCESS INDICATORS

✅ Docker services running:
```bash
docker-compose ps
# Shows: Up (healthy) for web and worker
```

✅ Web accessible:
```bash
curl http://localhost:8000/admin/login/
# Returns HTML without errors
```

✅ Admin user created:
```bash
docker-compose exec web python manage.py shell
>>> from django.contrib.auth.models import User
>>> User.objects.count()
# Returns: 1 (your admin user)
```

✅ Everything working:
- Access http://localhost:8000/admin/
- Login successful
- See dashboard

---

## 🔄 DAILY WORKFLOW

### Start of Day
```bash
docker-compose up -d
docker-compose logs -f
# Monitor until both services show "Up"
```

### During Day
```bash
# Keep monitoring logs
docker-compose logs -f

# Work with admin interface
# http://localhost:8000/admin/

# Run commands as needed
docker-compose exec web python manage.py <command>
```

### End of Day
```bash
# Data is persisted in db_data/

# Stop services (optional, can leave running)
docker-compose down

# Restart tomorrow
docker-compose up -d
```

---

## 📋 REFERENCE CARD CHECKLIST

Print or bookmark this file if:
- [ ] First time setting up Docker
- [ ] Need quick command reference
- [ ] Want quick troubleshooting guide
- [ ] Need to onboard someone else

Keep handy for first week until comfortable with commands.

---

**Ready? Start with: `docker-compose up -d`**
