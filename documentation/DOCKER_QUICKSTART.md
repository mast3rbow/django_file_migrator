# Docker Quick Navigation

Quick reference to Docker-related files and documentation.

---

## Start Here (In Order)

### 1️⃣ Read First
📄 **[DOCKER_DEPLOYMENT_SUMMARY.md](DOCKER_DEPLOYMENT_SUMMARY.md)**
- Overview of Docker setup
- 5-minute quick start
- Key configuration explained
- Common operations

### 2️⃣ Setup Encryption
📄 **[DOCKER_ENV_SETUP.md](DOCKER_ENV_SETUP.md)**
- Generate encryption key (IMPORTANT!)
- Update docker-compose.yml
- Create admin user
- Access application

### 3️⃣ Run Application
📄 **[DOCKER_DEPLOYMENT.md](DOCKER_DEPLOYMENT.md)**
- Detailed operations guide
- All Docker commands
- Troubleshooting
- Monitoring & maintenance
- Production upgrade path

---

## Quick Commands

```bash
# Start (Windows)
.\docker-start.ps1

# Start (Linux/Mac)
./docker-start.sh

# Or manually start
docker-compose up -d

# Create admin user
docker-compose exec web python manage.py createsuperuser

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

---

## Configuration Files

| File | Purpose |
|------|---------|
| `Dockerfile` | Container image (Python 3.11-slim) |
| `docker-compose.yml` | Web + Worker services + SQLite |
| `.dockerignore` | Exclude files from image |
| `requirements.txt` | Python dependencies |
| `requirements-docker.txt` | Minimal deps (comments show upgrades) |

---

## Startup Scripts

| File | OS | Purpose |
|------|-----|---------|
| `docker-start.ps1` | Windows | Check Docker, build, start, show status |
| `docker-start.sh` | Linux/Mac | Check Docker, build, start, show status |

---

## Documentation

| File | Topics |
|------|--------|
| `DOCKER_DEPLOYMENT_SUMMARY.md` | Overview, quick start, architecture, performance |
| `DOCKER_ENV_SETUP.md` | Encryption key setup, admin creation, troubleshooting |
| `DOCKER_DEPLOYMENT.md` | Operations, commands, maintenance, production upgrade |
| `LOW_RESOURCE_GUIDE.md` | System requirements, optimization, monitoring |
| `SQLITE_DB_WORKER_CONFIG.md` | Database worker details, task storage, performance |

---

## Architecture

```
┌─────────────────────────────────────┐
│   Your Computer                     │
├─────────────────────────────────────┤
│                                     │
│  ┌──────────────┐  ┌──────────────┐│
│  │  Web Service │  │Worker Service││
│  │  Port 8000   │  │ Background   ││
│  │  Django      │  │ Tasks        ││
│  │  50MB RAM    │  │ 100MB RAM    ││
│  └──────────────┘  └──────────────┘│
│         ▲                  ▲        │
│         │────SQLite────────│        │
│              db.sqlite3    │        │
│              (5-50MB)      │        │
│                            │        │
│         ┌──────────────────┘        │
│         │  Volumes                  │
│         ├─ ./db_data (persistent)   │
│         └─ ./ (live code reload)    │
│                                     │
└─────────────────────────────────────┘

Total Memory: ~200-250MB
Total Storage: ~100-200MB
External Dependencies: None
```

---

## Environment Setup Checklist

- [ ] Docker installed and running
- [ ] Read DOCKER_DEPLOYMENT_SUMMARY.md
- [ ] Generate encryption key (DOCKER_ENV_SETUP.md)
- [ ] Update ENCRYPTION_KEY in docker-compose.yml
- [ ] Run `docker-compose up -d` (or use startup script)
- [ ] Wait for services to start (~5-10 seconds)
- [ ] Create admin user: `docker-compose exec web python manage.py createsuperuser`
- [ ] Access http://localhost:8000/admin/
- [ ] Login with admin credentials

---

## Operation Checklist (Daily Use)

### Start Day

```bash
docker-compose up -d
docker-compose logs -f
# Verify both services running
```

### Work

```bash
# Edit code (changes live reload)
# Access http://localhost:8000
# Monitor with docker-compose logs -f
```

### End Day

```bash
# Optional: Stop services
docker-compose down

# Data persists in db_data/
# Restart next day with: docker-compose up -d
```

---

## Useful Commands Reference

### Status

```bash
docker-compose ps              # Check services
docker-compose logs -f         # View all logs
docker-compose logs -f web     # Web service logs
docker-compose logs -f worker  # Worker service logs
docker stats                   # Resource usage
```

### Admin

```bash
docker-compose exec web python manage.py createsuperuser
docker-compose exec web python manage.py changepassword <user>
docker-compose exec web python manage.py shell
```

### Database

```bash
docker-compose exec web sqlite3 db.sqlite3
docker-compose exec web python manage.py migrate
docker-compose exec web python manage.py showmigrations
```

### Control

```bash
docker-compose restart         # Restart services
docker-compose restart web     # Restart web only
docker-compose stop            # Stop (data persists)
docker-compose down            # Stop and remove containers
docker-compose down -v         # Stop and delete volumes (WARNING!)
```

### Build

```bash
docker-compose build           # Build images
docker-compose build --no-cache # Fresh build
docker-compose build --pull    # Update base image
```

---

## Troubleshooting Quick Links

| Issue | Solution |
|-------|----------|
| Services won't start | See DOCKER_DEPLOYMENT.md - Containers Won't Start |
| Port 8000 in use | See DOCKER_DEPLOYMENT.md - Port Already in Use |
| Worker not processing | See DOCKER_DEPLOYMENT.md - Worker Not Processing Tasks |
| Database locked | See DOCKER_DEPLOYMENT.md - Database Locked |
| Out of memory | See LOW_RESOURCE_GUIDE.md - Reduce Memory Usage |
| Can't create admin | See DOCKER_ENV_SETUP.md - Can't Create Admin User |

---

## Next Steps After Docker Setup

1. **Access Dashboard**: http://localhost:8000/admin/
2. **Configure Dropbox**: Follow WORKFLOW.md - Step 1: Configure Dropbox
3. **Configure SharePoint**: Follow WORKFLOW.md - Step 2: Configure SharePoint
4. **First Migration**: Follow WORKFLOW.md - Step 3: Perform Migration
5. **Monitor**: Use dashboard at http://localhost:8000

---

## Production Deployment

For production use, see:

1. **DOCKER_DEPLOYMENT.md** - Production Deployment section
2. **LOW_RESOURCE_GUIDE.md** - Production Deployment (Lightweight) section
3. **SQLITE_DB_WORKER_CONFIG.md** - Production Considerations section

Upgrade to PostgreSQL + Redis when:
- > 100 concurrent users
- > 10,000 migrations/day
- Need high availability
- Multiple servers

---

## File Size Reference

| Component | Size |
|-----------|------|
| Docker image | ~600MB |
| Python dependencies | ~400MB (installed) |
| SQLite database | 5-50MB |
| Application code | ~2MB |
| Logs | <10MB |

---

## Resource Usage (Running)

| Resource | Usage |
|----------|-------|
| Memory | ~200-250MB |
| CPU | <5% idle |
| Disk I/O | Minimal |
| Network | None (local) |

---

## Support Documentation

- **[QUICKSTART.md](QUICKSTART.md)** - Full installation guide
- **[WORKFLOW.md](WORKFLOW.md)** - First migration walkthrough
- **[ARCHITECTURE_ENFORCEMENT.md](ARCHITECTURE_ENFORCEMENT.md)** - System design
- **[LOW_RESOURCE_GUIDE.md](LOW_RESOURCE_GUIDE.md)** - Optimization
- **[API_EXAMPLES.md](API_EXAMPLES.md)** - API usage examples

---

## Summary

**Docker + SQLite + Database Worker = Perfect for local development**

```bash
# 5 commands to run app
git clone ...                                          # Clone repo
cd django_file_migrator                                # Enter directory
.\docker-start.ps1                                    # Start (or ./docker-start.sh on Mac/Linux)
docker-compose exec web python manage.py createsuperuser  # Create admin
# Open http://localhost:8000/admin/ in browser        # Access dashboard
```

---

**Questions? See the detailed guide in [DOCKER_DEPLOYMENT.md](DOCKER_DEPLOYMENT.md)**
