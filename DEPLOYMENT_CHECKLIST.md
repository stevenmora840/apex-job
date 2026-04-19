# APEX Job - VPS Deployment Checklist

## System Ready ✓

### Created Files:
- [x] `DEPLOYMENT.md` - Full deployment guide (manual steps)
- [x] `VPS_QUICK_START.md` - 5-minute quick start guide
- [x] `deploy.sh` - One-click automated deployment script
- [x] `.env.example` - Configuration template
- [x] `systemd/apex-api.service` - API service definition
- [x] `systemd/apex-scheduler.service` - Scheduler service definition
- [x] `nginx/apex-job.conf` - Nginx reverse proxy config

## Pre-Deployment Checklist

Before deploying to Hostinger, verify:

- [ ] **GitHub Repository** - Code pushed to GitHub (needed for VPS git clone)
  - Command: `git remote -v` (check if origin exists)
  - If missing: Create repo on GitHub and push

- [ ] **Claude API Key** - Available
  - Get from: https://console.anthropic.com/

- [ ] **LinkedIn Credentials** - Available
  - Email & password ready
  - Note: May need to enable "Less secure app access"

- [ ] **Hostinger VPS** - Provisioned
  - OS: Ubuntu 22.04 LTS
  - At least 2GB RAM recommended
  - SSH access confirmed

- [ ] **Domain (Optional)** - Registered and ready
  - DNS pointing to Hostinger (if using domain)
  - Not required, can use IP address initially

## Deployment Steps

### Step 1: Prepare GitHub (5 min)
```bash
cd /path/to/apex-job
git add .
git commit -m "Production deployment ready"
git push origin main
```

### Step 2: Connect to VPS (1 min)
```bash
ssh root@your-vps-ip
# Enter password
```

### Step 3: Run Deploy Script (5-10 min)
```bash
cd /tmp
wget https://raw.githubusercontent.com/YOUR-USERNAME/apex-job/main/deploy.sh
bash deploy.sh
```

### Step 4: Configure Environment (2 min)
```bash
nano /opt/apex-job/.env
# Fill in: ANTHROPIC_API_KEY, LINKEDIN_EMAIL, LINKEDIN_PASSWORD
# Ctrl+X → Y → Enter
```

### Step 5: Setup Domain/SSL (Optional, 5 min)
```bash
nano /etc/nginx/sites-available/apex-job.conf
# Update: your-domain.com → your-actual-domain.com

systemctl reload nginx

apt install certbot python3-certbot-nginx
certbot certonly --nginx -d your-domain.com
```

### Step 6: Verify Services (2 min)
```bash
systemctl status apex-api
systemctl status apex-scheduler
curl http://localhost:8000/docs
```

## Total Deployment Time: ~20-30 minutes

## Post-Deployment

### Access Application:
- Dashboard: `http://your-vps-ip:8000`
- API Docs: `http://your-vps-ip:8000/docs`
- With domain: `https://your-domain.com`

### Run Commands:
```bash
ssh root@your-vps-ip
cd /opt/apex-job
source venv/bin/activate

# Discover jobs
python main.py discover

# Score jobs  
python main.py match

# Apply to jobs
python main.py apply

# View status
python main.py status
```

### Monitor Services:
```bash
# View API logs
journalctl -u apex-api -f

# View scheduler logs
journalctl -u apex-scheduler -f

# Check resources
htop
```

## Production Recommendations

### Security
- [ ] Change SSH port from 22
- [ ] Setup firewall (ufw)
- [ ] Disable password login, use SSH keys only
- [ ] Enable fail2ban
- [ ] Keep system updated

### Backups
- [ ] Setup automated daily backups
- [ ] Test restore procedure
- [ ] Store backups off-site

### Monitoring
- [ ] Setup uptime monitoring (Hostinger provides this)
- [ ] Setup error alerting
- [ ] Monitor disk space
- [ ] Monitor CPU/memory usage

### Database
- [ ] Switch to PostgreSQL for production (SQLite for dev only)
- [ ] Setup automated database backups
- [ ] Configure WAL mode for SQLite if staying

### Performance
- [ ] Setup caching (Redis) - optional
- [ ] Configure rate limiting
- [ ] Setup CDN for static files - optional
- [ ] Monitor API response times

## File Structure on VPS

```
/opt/apex-job/
├── venv/                    # Python environment
├── apex/                    # Application code
├── config/                  # Configuration files
├── data/
│   ├── apex_job.db         # SQLite database
│   ├── logs/               # Application logs
│   └── resumes/            # Resume PDFs
├── systemd/                # Service files (copied to /etc/systemd/system/)
├── nginx/                  # Nginx config (copied to /etc/nginx/sites-available/)
├── .env                    # Environment variables (create during setup)
├── main.py                 # CLI entry point
├── requirements.txt        # Python dependencies
└── README.md
```

## Environment Variables Reference

```
ANTHROPIC_API_KEY=sk-ant-api03-xxxxx
LINKEDIN_EMAIL=user@gmail.com
LINKEDIN_PASSWORD=password
DATABASE_URL=sqlite:///data/apex_job.db
APP_ENV=production
APP_DEBUG=false
LOG_LEVEL=INFO
```

## Troubleshooting Commands

```bash
# Check service status
systemctl status apex-api

# View service logs
journalctl -u apex-api -f

# Restart service
systemctl restart apex-api

# Check port is listening
netstat -tulpn | grep 8000

# Test database
cd /opt/apex-job && sqlite3 data/apex_job.db ".tables"

# Clear database locks (if stuck)
rm data/apex_job.db-shm data/apex_job.db-wal
```

## Support Links

- Hostinger Docs: https://support.hostinger.com/
- Ubuntu Docs: https://ubuntu.com/support
- Nginx Docs: https://nginx.org/en/docs/
- Python Docs: https://docs.python.org/3/
- FastAPI Docs: https://fastapi.tiangolo.com/

---

**System ready for VPS deployment!** 🚀
