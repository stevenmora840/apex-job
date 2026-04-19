# APEX Job - Hostinger VPS Deployment Guide

## Prerequisites
- Hostinger VPS with Ubuntu 22.04 LTS
- SSH access to server
- Domain name (optional but recommended)

## Quick Start (5 minutes)

### 1. SSH into your VPS
```bash
ssh root@your_vps_ip
```

### 2. Download & Run Setup Script
```bash
cd /opt
wget https://your-deployment-url/deploy.sh
bash deploy.sh
```

## Manual Deployment Steps

### 1. System Setup
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python 3.11+
sudo apt install -y python3.11 python3.11-venv python3-pip
sudo apt install -y build-essential libssl-dev libffi-dev python3-dev

# Install other dependencies
sudo apt install -y git curl wget nginx supervisor
sudo apt install -y postgresql postgresql-contrib
```

### 2. Create App Directory
```bash
sudo mkdir -p /opt/apex-job
sudo chown $USER:$USER /opt/apex-job
cd /opt/apex-job
```

### 3. Clone Repository
```bash
git clone <your-repo-url> .
```

### 4. Setup Python Environment
```bash
python3.11 -m venv venv
source venv/bin/activate
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
playwright install
```

### 5. Configure Environment
```bash
cp .env.example .env
# Edit .env with your values
nano .env
```

### 6. Setup Database
```bash
# If using SQLite (default)
python main.py init

# If using PostgreSQL
createdb apex_job
# Update .env with DATABASE_URL=postgresql://...
```

### 7. Configure Supervisor (for background services)
```bash
sudo cp systemd/apex-api.service /etc/systemd/system/
sudo cp systemd/apex-scheduler.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable apex-api apex-scheduler
sudo systemctl start apex-api apex-scheduler
```

### 8. Configure Nginx Reverse Proxy
```bash
sudo cp nginx/apex-job.conf /etc/nginx/sites-available/
sudo ln -s /etc/nginx/sites-available/apex-job.conf /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### 9. Setup SSL Certificate (Let's Encrypt)
```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot certonly --nginx -d your-domain.com
```

### 10. Verify Services
```bash
systemctl status apex-api
systemctl status apex-scheduler
curl http://localhost:8000/docs
```

## File Structure

```
/opt/apex-job/
├── apex/                    # Main application
├── config/                  # Configuration files
├── data/                    # Database & data files
├── systemd/                 # Service files
├── nginx/                   # Nginx config
├── scripts/                 # Utility scripts
├── main.py                  # CLI entry point
├── requirements.txt         # Python dependencies
├── .env                     # Environment variables (create this)
└── README.md
```

## Environment Variables (.env)

```
# Claude API
ANTHROPIC_API_KEY=sk-ant-api03-xxxxx

# LinkedIn Credentials
LINKEDIN_EMAIL=your-email@gmail.com
LINKEDIN_PASSWORD=your-password

# Database (optional, defaults to SQLite)
DATABASE_URL=sqlite:///data/apex_job.db

# Application
APP_ENV=production
APP_DEBUG=false
APP_PORT=8000

# Gmail/Calendar (optional)
GMAIL_CREDENTIALS_PATH=config/gmail_credentials.json
GCAL_TOKEN_PATH=config/gcal_token.json

# Logging
LOG_LEVEL=INFO
LOG_FILE=data/logs/apex.log
```

## Running Commands

### Start API Dashboard
```bash
python main.py dashboard --host 0.0.0.0 --port 8000
```

### Run Job Discovery
```bash
python main.py discover
```

### Run Job Matching/Scoring
```bash
python main.py match --batch 50
```

### Apply to Jobs
```bash
python main.py apply
```

### View Status
```bash
python main.py status
```

## Monitoring

### Check Service Status
```bash
systemctl status apex-api
systemctl status apex-scheduler
journalctl -u apex-api -f      # View live logs
journalctl -u apex-scheduler -f
```

### View Application Logs
```bash
tail -f data/logs/apex.log
```

### Monitor Resources
```bash
htop
df -h
```

## Backup & Restore

### Backup Database
```bash
cp data/apex_job.db data/apex_job.db.backup.$(date +%s)
```

### Backup to Remote
```bash
rsync -avz /opt/apex-job/data/ backup-server:/backups/apex-job/
```

### Restore from Backup
```bash
cp data/apex_job.db.backup.TIMESTAMP data/apex_job.db
```

## Updating the Application

```bash
cd /opt/apex-job
git pull origin main
source venv/bin/activate
pip install -r requirements.txt
systemctl restart apex-api apex-scheduler
```

## Troubleshooting

### Port Already in Use
```bash
sudo lsof -i :8000
sudo kill -9 <PID>
```

### Permission Denied
```bash
sudo chown -R $USER:$USER /opt/apex-job
chmod -R 755 /opt/apex-job
```

### Database Locked
```bash
rm data/apex_job.db-shm data/apex_job.db-wal
```

### Playwright Browser Issues
```bash
playwright install
sudo apt install -y libglib2.0-0 libnss3 libnspr4 libdbus-1-3 libatk1.0-0
```

## Security Checklist

- [ ] Change default passwords
- [ ] Configure firewall (ufw)
- [ ] Enable SSH key authentication
- [ ] Setup SSL/TLS certificates
- [ ] Configure rate limiting on API
- [ ] Setup automated backups
- [ ] Monitor error logs regularly
- [ ] Keep system packages updated

## Support

For issues, check:
1. Service logs: `journalctl -u apex-api -f`
2. Application logs: `tail -f data/logs/apex.log`
3. System resources: `htop`
4. Network: `netstat -tulpn | grep 8000`
