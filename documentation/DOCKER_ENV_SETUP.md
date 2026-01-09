# Docker Environment Setup

Quick guide to set up encryption key and start the application.

---

## Step 1: Generate Encryption Key

The application needs an encryption key to secure Dropbox and SharePoint credentials.

### Option A: Generate Using Django (Easiest)

```bash
# Linux/Mac
docker-compose exec web python manage.py generate_encryption_key

# Windows PowerShell
docker-compose exec web python manage.py generate_encryption_key
```

Copy the generated key (looks like: `fernet_key=...`)

### Option B: Generate Manually

```bash
# Linux/Mac/Windows PowerShell
docker-compose exec web python << EOF
from cryptography.fernet import Fernet
key = Fernet.generate_key()
print(f"ENCRYPTION_KEY={key.decode()}")
EOF
```

### Option C: Use Random Key (Development Only)

For quick testing, use any non-empty string:

```bash
ENCRYPTION_KEY="dev-key-change-in-production-12345"
```

---

## Step 2: Update docker-compose.yml

Add your encryption key to `docker-compose.yml`:

```yaml
services:
  web:
    environment:
      ENCRYPTION_KEY: "fernet_key=..."  # Paste your key here
      
  worker:
    environment:
      ENCRYPTION_KEY: "fernet_key=..."  # Same key for both
```

---

## Step 3: Start Services

### Windows (PowerShell)

```bash
# Make script executable (one-time)
# Already executable on PowerShell

# Run startup script
.\docker-start.ps1

# Or manually
docker-compose up -d
```

### Linux/Mac

```bash
# Make script executable (one-time)
chmod +x docker-start.sh

# Run startup script
./docker-start.sh

# Or manually
docker-compose up -d
```

### Manual Startup (Any OS)

```bash
# Build images
docker-compose build

# Start services
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f
```

---

## Step 4: Create Admin User

```bash
docker-compose exec web python manage.py createsuperuser
```

Follow the prompts:
- Username: (enter your choice)
- Email: (enter your email)
- Password: (enter secure password)

---

## Step 5: Access Application

### Web Application
- URL: **http://localhost:8000**

### Django Admin
- URL: **http://localhost:8000/admin/**
- Login with credentials from Step 4

### Database (SQLite)
- Location: `./db_data/db.sqlite3`
- Size: ~1MB initially

---

## Environment Variables Reference

### Required for Security

| Variable | Example | Notes |
|----------|---------|-------|
| `ENCRYPTION_KEY` | `fernet_key=...` | Encrypts stored credentials |

### Development

| Variable | Default | Purpose |
|----------|---------|---------|
| `DEBUG` | `True` | Show debug info (disable in production) |
| `SECRET_KEY` | `dev-secret-...` | Django secret (change in production) |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | Allowed domains |

### Database

SQLite location: `./db_data/db.sqlite3`

To use PostgreSQL (production), set:
```yaml
DATABASE_URL: postgresql://user:pass@host:5432/dbname
```

---

## First Launch Checklist

- [ ] Docker installed and running
- [ ] `docker-compose.yml` has encryption key
- [ ] `docker-compose up -d` successful
- [ ] Admin user created
- [ ] Can access http://localhost:8000/admin/
- [ ] Can login with admin credentials

---

## Troubleshooting

### Services Won't Start

```bash
# Check logs
docker-compose logs -f

# Common issues:
# 1. Port 8000 in use: Change in docker-compose.yml
# 2. No encryption key: Add ENCRYPTION_KEY to docker-compose.yml
# 3. Docker not running: Start Docker Desktop
```

### Can't Create Admin User

```bash
# Check web service is running
docker-compose ps web

# Check logs
docker-compose logs web

# Try again
docker-compose exec web python manage.py createsuperuser
```

### Database Errors

```bash
# Reset database (destructive!)
docker-compose down -v

# Rebuild and restart
docker-compose build
docker-compose up -d
```

---

## Next Steps

After setup:

1. **Access Admin Dashboard**: http://localhost:8000/admin/
2. **Configure Dropbox**: See WORKFLOW.md step 1
3. **Configure SharePoint**: See WORKFLOW.md step 2
4. **Start Migration**: See WORKFLOW.md step 3
5. **Monitor Progress**: Watch dashboard at http://localhost:8000

---

## Summary

**Three commands to run**:

1. Generate encryption key (or set manually)
2. Update `docker-compose.yml` with encryption key
3. Run `docker-compose up -d`
4. Create admin user: `docker-compose exec web python manage.py createsuperuser`
5. Access at http://localhost:8000/admin/

That's it! Application is ready for use.
