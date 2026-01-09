# Docker Setup Checklist ✅

Complete checklist for Docker deployment configuration.

---

## Pre-Deployment Checklist

### Prerequisites
- [ ] Docker installed ([Get Docker](https://www.docker.com/products/docker-desktop))
- [ ] Docker Desktop running (or Docker daemon on Linux)
- [ ] Project cloned/extracted
- [ ] Terminal/PowerShell open in project root

### Project Structure
- [ ] `Dockerfile` exists
- [ ] `docker-compose.yml` exists
- [ ] `.dockerignore` exists
- [ ] `requirements.txt` exists
- [ ] `manage.py` exists
- [ ] `dropbox_sp_migrator/` directory exists
- [ ] `migration/` directory exists
- [ ] `db_data/` directory created (will be created by docker)

---

## Configuration Checklist

### Docker Files
- [x] `Dockerfile` - Updated for lightweight setup (Python 3.11-slim)
- [x] `docker-compose.yml` - Updated for SQLite + database worker
- [x] `.dockerignore` - Created for build optimization

### Startup Scripts
- [x] `docker-start.ps1` - Created for Windows PowerShell
- [x] `docker-start.sh` - Created for Linux/Mac Bash
- [ ] Make shell script executable: `chmod +x docker-start.sh`

### Dependencies
- [x] `requirements.txt` - Verified (Django, django-q2, Dropbox SDK, MSAL, cryptography)
- [x] `requirements-docker.txt` - Created with comments on optional packages

### Environment Setup
- [ ] Encryption key generated: `docker-compose exec web python manage.py generate_encryption_key`
- [ ] `ENCRYPTION_KEY` added to `docker-compose.yml` (both web and worker)
- [ ] `SECRET_KEY` verified in `docker-compose.yml`
- [ ] `ALLOWED_HOSTS` verified in `docker-compose.yml`

---

## Startup Checklist

### Build Phase
- [ ] Navigate to project directory: `cd django_file_migrator`
- [ ] Verify `docker-compose.yml` has encryption key
- [ ] Build images: `docker-compose build`
- [ ] Check for build errors in console
- [ ] Verify both web and worker images built

### Launch Phase
- [ ] Start services: `docker-compose up -d`
- [ ] Wait 5-10 seconds for services to initialize
- [ ] Check status: `docker-compose ps`
- [ ] Verify "django-migrator-web" shows "Up (healthy)"
- [ ] Verify "django-migrator-worker" shows "Up"
- [ ] View logs: `docker-compose logs -f`
- [ ] No ERROR messages in logs

### Admin User Creation
- [ ] Run: `docker-compose exec web python manage.py createsuperuser`
- [ ] Enter username (e.g., "admin")
- [ ] Enter email
- [ ] Enter password (twice)
- [ ] Confirm: "Superuser created successfully"

### Access Verification
- [ ] Open browser: http://localhost:8000/admin/
- [ ] Login page appears
- [ ] Login with admin credentials
- [ ] Dashboard loads without errors
- [ ] Verify no error 500 messages

---

## Documentation Checklist

### Created Files
- [x] `DOCKER_README.md` - Quick overview
- [x] `DOCKER_QUICKSTART.md` - Navigation guide
- [x] `DOCKER_ENV_SETUP.md` - Setup instructions
- [x] `DOCKER_DEPLOYMENT_SUMMARY.md` - Architecture overview
- [x] `DOCKER_DEPLOYMENT.md` - Comprehensive guide
- [x] `DOCKER_REFERENCE_CARD.md` - Quick reference
- [x] `DOCKER_COMPLETE.md` - Configuration summary
- [x] `DOCKER_SETUP_CHECKLIST.md` - This file

### Documentation Quality
- [x] All files have clear TOC
- [x] Code examples included
- [x] Troubleshooting sections present
- [x] Architecture diagrams included
- [x] Quick reference provided

---

## Verification Checklist

### Docker Status
```bash
# Check this - should show all healthy/up
docker-compose ps
```
- [ ] Web: Up (healthy)
- [ ] Worker: Up

### Service Verification
```bash
# Check this - should return HTML
curl http://localhost:8000/admin/login/
```
- [ ] HTTP 200 response
- [ ] HTML content returned
- [ ] No connection errors

### Database Status
```bash
# Check this - should find 1 user (your admin)
docker-compose exec web python manage.py shell
>>> from django.contrib.auth.models import User
>>> User.objects.count()
```
- [ ] Returns: 1 (your admin user)

### Logs Status
```bash
# Check this - should have no ERROR
docker-compose logs | grep ERROR
```
- [ ] No ERROR messages
- [ ] No exception tracebacks
- [ ] No connection failed messages

---

## Performance Checklist

### Memory Usage
```bash
docker stats
```
- [ ] Web service: 40-60MB
- [ ] Worker service: 80-120MB
- [ ] Total: < 300MB

### Disk Usage
```bash
ls -lh db_data/db.sqlite3
du -sh docker images
```
- [ ] Database file: ~1-5MB (initial)
- [ ] Docker images: ~600MB

### Startup Time
- [ ] Services start: < 10 seconds
- [ ] Dashboard loads: < 2 seconds
- [ ] Admin login: < 1 second

---

## Data Persistence Checklist

### Volume Mounting
- [ ] `db_data/` directory exists
- [ ] Volume mounted in docker-compose.yml
- [ ] Database file located: `db_data/db.sqlite3`

### Persistence Test
```bash
# Stop and restart - data should persist
docker-compose down
docker-compose up -d
docker-compose exec web python manage.py shell
>>> from django.contrib.auth.models import User
>>> User.objects.count()
```
- [ ] Still returns: 1 (admin user persists)
- [ ] Database file unchanged
- [ ] No data loss after restart

### Backup Procedure
- [ ] Created backup directory: `mkdir -p backups`
- [ ] Backup script working: `cp db_data/db.sqlite3 backups/db.sqlite3.backup`
- [ ] Restore procedure documented
- [ ] Tested restore from backup

---

## Security Checklist

### Encryption Key
- [ ] Key generated using Django management command
- [ ] Key is Fernet format (starts with `fernet_key=`)
- [ ] Key stored in `docker-compose.yml`
- [ ] Key in both web and worker services
- [ ] No hardcoded keys in code

### Django Settings
- [ ] DEBUG = True (acceptable for development)
- [ ] SECRET_KEY set to non-default value
- [ ] ALLOWED_HOSTS configured appropriately
- [ ] No sensitive data in logs

### Database Security
- [ ] SQLite file has restricted permissions (if on server)
- [ ] Database backup kept secure
- [ ] No database credentials in environment variables (not needed for SQLite)

---

## Testing Checklist

### Basic Operations
- [ ] Access admin dashboard: http://localhost:8000/admin/
- [ ] Login with admin account
- [ ] Navigate to Django admin panels
- [ ] Create test customer record
- [ ] View task queue (should be empty initially)

### Service Communication
- [ ] Web service connects to database
- [ ] Worker service connects to database
- [ ] No database lock errors
- [ ] Tasks can be created and retrieved

### Code Reload
- [ ] Edit a template or view
- [ ] Refresh browser (no need to rebuild)
- [ ] Changes visible immediately
- [ ] No errors on page load

---

## Troubleshooting Checklist

### Common Issues
- [ ] Port 8000 conflict: Change in docker-compose.yml if needed
- [ ] Docker not running: Start Docker Desktop/service
- [ ] Build fails: Check Docker logs with `docker-compose logs`
- [ ] Can't connect: Verify `docker-compose ps` shows healthy
- [ ] Database errors: Check `docker-compose logs` for SQLite errors

### Resolution Steps
- [ ] If stuck, consult: DOCKER_REFERENCE_CARD.md
- [ ] For detailed help: DOCKER_DEPLOYMENT.md
- [ ] For setup issues: DOCKER_ENV_SETUP.md
- [ ] For architecture: DOCKER_DEPLOYMENT_SUMMARY.md

---

## Final Verification

### Before Proceeding to WORKFLOW.md
- [ ] Docker services running and healthy
- [ ] Admin dashboard accessible
- [ ] Admin user created and functional
- [ ] Database persisting data
- [ ] Logs show no errors
- [ ] Memory usage acceptable
- [ ] Can create test records

### Sign-Off
- [ ] All checkboxes above are checked
- [ ] No ERROR messages in logs
- [ ] Services healthy and responsive
- [ ] Ready to follow WORKFLOW.md

---

## Deployment Summary

### What Was Configured
✅ Dockerfile - Lightweight Python 3.11-slim image
✅ docker-compose.yml - Web + Worker services with SQLite
✅ Startup scripts - Windows and Linux/Mac
✅ Documentation - 7 comprehensive guides

### Current Setup
- **Database**: SQLite (file-based)
- **Task Queue**: django-q2 database worker
- **Web Server**: Django development server
- **Memory**: ~200-250MB total
- **Storage**: ~100MB (grows with usage)

### Next Steps
1. ✅ Setup complete (you are here)
2. ⏭️ Follow [DOCKER_ENV_SETUP.md](DOCKER_ENV_SETUP.md)
3. ⏭️ Run `docker-compose up -d`
4. ⏭️ Create admin user
5. ⏭️ Access http://localhost:8000/admin/
6. ⏭️ Follow [WORKFLOW.md](WORKFLOW.md) for first migration

---

## Quick Reference

### Start Services
```bash
docker-compose up -d
```

### Create Admin
```bash
docker-compose exec web python manage.py createsuperuser
```

### View Logs
```bash
docker-compose logs -f
```

### Stop Services
```bash
docker-compose down
```

### Check Status
```bash
docker-compose ps
```

---

## Additional Notes

**Date Completed**: _______________

**Docker Version**: _______________

**OS**: [ ] Windows [ ] Mac [ ] Linux

**Notes/Issues**: 

_________________________________________________________________________

_________________________________________________________________________

---

**All checked? You're ready to go! 🚀**

→ Next: Follow [DOCKER_ENV_SETUP.md](DOCKER_ENV_SETUP.md)
