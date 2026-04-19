# APEX Job - Hostinger VPS Quick Start (5 minutes)

## 1. Get Your Hostinger VPS Details

From Hostinger dashboard, copy:
- **IP Address**: `xxx.xxx.xxx.xxx`
- **Username**: `root` (or your username)
- **Password**: (check email)
- **Domain**: (optional, you can add later)

## 2. Connect to Your VPS

Open your terminal and SSH in:
```bash
ssh root@xxx.xxx.xxx.xxx
# Enter password when prompted
```

## 3. Run One-Click Deploy

Copy and paste this entire command:
```bash
cd /tmp && wget https://raw.githubusercontent.com/yourusername/apex-job/main/deploy.sh && bash deploy.sh
```

> Replace `yourusername` with your actual GitHub username

**What the script does:**
- ✓ Updates system
- ✓ Installs Python 3.11 & dependencies
- ✓ Clones your repository
- ✓ Creates virtual environment
- ✓ Installs Python packages
- ✓ Sets up database
- ✓ Configures Nginx
- ✓ Starts background services

## 4. Configure Your Settings

When prompted, edit `.env`:
```bash
nano /opt/apex-job/.env
```

Fill in:
- `ANTHROPIC_API_KEY` - Get from Claude API dashboard
- `LINKEDIN_EMAIL` - Your LinkedIn email
- `LINKEDIN_PASSWORD` - Your LinkedIn password

Save: `Ctrl+X` → `Y` → `Enter`

## 5. Set Up Your Domain (Optional)

If you have a domain:

### Update Nginx config:
```bash
nano /etc/nginx/sites-available/apex-job.conf
```
Change `your-domain.com` to your actual domain

### Install SSL (free):
```bash
apt install certbot python3-certbot-nginx
certbot certonly --nginx -d your-domain.com
```

Update Nginx:
```bash
systemctl reload nginx
```

## 6. Access Your Application

### Via IP (immediate):
```
http://xxx.xxx.xxx.xxx:8000
```

### Via Domain (after DNS setup):
```
https://your-domain.com
```

### API Docs:
```
http://xxx.xxx.xxx.xxx:8000/docs
```

## 7. Run Commands

SSH into your VPS and run:

```bash
# Discover jobs
python /opt/apex-job/main.py discover

# Score jobs
python /opt/apex-job/main.py match --batch 50

# Apply to jobs
python /opt/apex-job/main.py apply

# View status
python /opt/apex-job/main.py status
```

## Common Issues & Fixes

### "Connection refused" on port 8000
```bash
systemctl restart apex-api
systemctl status apex-api  # Check if running
```

### Service not starting
```bash
journalctl -u apex-api -n 20  # View last 20 errors
```

### Database errors
```bash
cd /opt/apex-job
rm data/apex_job.db-shm data/apex_job.db-wal  # Clear locks
python main.py init  # Reinitialize
```

### Playwright issues
```bash
playwright install
apt install -y libglib2.0-0 libnss3 libnspr4 libdbus-1-3
```

## Monitoring

### View API logs (real-time):
```bash
journalctl -u apex-api -f
```

### View scheduler logs:
```bash
journalctl -u apex-scheduler -f
```

### Check system resources:
```bash
htop
df -h
```

## Update Your Application

Pull latest code and restart:
```bash
cd /opt/apex-job
git pull origin main
systemctl restart apex-api apex-scheduler
```

## Need Help?

Check the full deployment guide:
```bash
cat /opt/apex-job/DEPLOYMENT.md
```

Or view your VPS logs:
```bash
tail -50 /var/log/syslog
```

## Hostinger Support

Hostinger VPS Dashboard:
- Manage resources
- Reboot server
- Check backups
- Monitor uptime

Hostinger Help: https://support.hostinger.com/
