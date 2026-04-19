#!/bin/bash
# APEX Job - Automated VPS Deployment Script
# Usage: bash deploy.sh

set -e  # Exit on error

echo "======================================"
echo "APEX Job - VPS Deployment"
echo "======================================"

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if running as root
if [[ $EUID -ne 0 ]]; then
   echo -e "${RED}This script must be run as root${NC}"
   exit 1
fi

# Step 1: Update System
echo -e "\n${YELLOW}[1/10]${NC} Updating system packages..."
apt update && apt upgrade -y
apt install -y python3.11 python3.11-venv python3-pip
apt install -y build-essential libssl-dev libffi-dev python3-dev
apt install -y git curl wget nginx supervisor
apt install -y libglib2.0-0 libnss3 libnspr4 libdbus-1-3 libatk1.0-0
echo -e "${GREEN}✓ System updated${NC}"

# Step 2: Create app directory
echo -e "\n${YELLOW}[2/10]${NC} Creating application directory..."
mkdir -p /opt/apex-job
mkdir -p /opt/apex-job/data/logs
cd /opt/apex-job
echo -e "${GREEN}✓ Directory created${NC}"

# Step 3: Clone repository
echo -e "\n${YELLOW}[3/10]${NC} Cloning repository..."
if [ ! -d ".git" ]; then
    git clone https://github.com/yourusername/apex-job.git .
else
    git pull origin main
fi
echo -e "${GREEN}✓ Repository cloned${NC}"

# Step 4: Setup Python environment
echo -e "\n${YELLOW}[4/10]${NC} Setting up Python virtual environment..."
python3.11 -m venv venv
source venv/bin/activate
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
playwright install
echo -e "${GREEN}✓ Virtual environment ready${NC}"

# Step 5: Create environment file
echo -e "\n${YELLOW}[5/10]${NC} Creating environment configuration..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo -e "${YELLOW}   Please edit .env with your credentials:${NC}"
    echo -e "   - ANTHROPIC_API_KEY"
    echo -e "   - LINKEDIN_EMAIL / LINKEDIN_PASSWORD"
    echo ""
    read -p "   Press ENTER after editing .env, or Ctrl+C to exit: "
else
    echo -e "${GREEN}   .env already exists${NC}"
fi
echo -e "${GREEN}✓ Environment configured${NC}"

# Step 6: Initialize database
echo -e "\n${YELLOW}[6/10]${NC} Initializing database..."
source venv/bin/activate
python main.py init
echo -e "${GREEN}✓ Database initialized${NC}"

# Step 7: Setup systemd services
echo -e "\n${YELLOW}[7/10]${NC} Installing systemd services..."
cp systemd/apex-api.service /etc/systemd/system/
cp systemd/apex-scheduler.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable apex-api apex-scheduler
echo -e "${GREEN}✓ Services configured${NC}"

# Step 8: Setup Nginx
echo -e "\n${YELLOW}[8/10]${NC} Configuring Nginx reverse proxy..."
cp nginx/apex-job.conf /etc/nginx/sites-available/
sed -i 's/your-domain.com/YOUR_DOMAIN_HERE/g' /etc/nginx/sites-available/apex-job.conf
ln -sf /etc/nginx/sites-available/apex-job.conf /etc/nginx/sites-enabled/
nginx -t
systemctl restart nginx
echo -e "${GREEN}✓ Nginx configured (update domain in /etc/nginx/sites-available/apex-job.conf)${NC}"

# Step 9: Create app user
echo -e "\n${YELLOW}[9/10]${NC} Creating application user..."
if ! id -u apex > /dev/null 2>&1; then
    useradd -r -s /bin/bash -d /opt/apex-job apex
    chown -R apex:apex /opt/apex-job
    echo -e "${GREEN}✓ User 'apex' created${NC}"
else
    chown -R apex:apex /opt/apex-job
    echo -e "${GREEN}✓ User 'apex' already exists${NC}"
fi

# Step 10: Start services
echo -e "\n${YELLOW}[10/10]${NC} Starting services..."
systemctl start apex-api apex-scheduler
sleep 2
echo -e "${GREEN}✓ Services started${NC}"

# Summary
echo -e "\n${GREEN}======================================"
echo "DEPLOYMENT COMPLETE!"
echo "======================================${NC}"
echo ""
echo -e "${YELLOW}Next Steps:${NC}"
echo "1. Update your domain name:"
echo "   nano /etc/nginx/sites-available/apex-job.conf"
echo "   systemctl reload nginx"
echo ""
echo "2. Setup SSL certificate:"
echo "   apt install certbot python3-certbot-nginx"
echo "   certbot certonly --nginx -d your-domain.com"
echo ""
echo "3. Check service status:"
echo "   systemctl status apex-api"
echo "   systemctl status apex-scheduler"
echo ""
echo "4. View application:"
echo "   http://localhost:8000/docs (if accessing locally)"
echo "   https://your-domain.com (after domain setup)"
echo ""
echo -e "${YELLOW}Useful Commands:${NC}"
echo "   View logs:     journalctl -u apex-api -f"
echo "   Restart API:   systemctl restart apex-api"
echo "   Stop services: systemctl stop apex-api apex-scheduler"
echo "   Update code:   cd /opt/apex-job && git pull && systemctl restart apex-api"
