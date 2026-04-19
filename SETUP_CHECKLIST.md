# APEX Job - Setup Checklist
## Use this to track your progress through the setup

---

## BEFORE YOU START

- [ ] You have about 1-2 hours available
- [ ] You have internet access
- [ ] You have a computer with a web browser
- [ ] You have a credit card (for Hostinger VPS)

---

## PHASE 1: CREATE ACCOUNTS (30 minutes)

### GitHub (Free)
- [ ] Go to https://github.com
- [ ] Click "Sign up"
- [ ] Enter email
- [ ] Create password (write it down!)
- [ ] Create username
- [ ] Click "Create account"
- [ ] Check email and verify
- [ ] **SAVE YOUR GitHub credentials**

### Claude API (Free with trial credits)
- [ ] Go to https://console.anthropic.com/
- [ ] Click "Sign up"
- [ ] Enter email
- [ ] Create password
- [ ] Verify email
- [ ] Click "API keys" in left menu
- [ ] Click "Create Key"
- [ ] Copy the key (starts with sk-ant-api03-)
- [ ] **SAVE YOUR Claude API key in a safe place**

### Hostinger VPS ($4-6/month)
- [ ] Go to https://www.hostinger.com/vps
- [ ] Click "Get Started"
- [ ] Choose cheapest plan (2GB RAM)
- [ ] Choose location (closest to you or USA)
- [ ] Click "Order Now"
- [ ] Create account (email, password, name)
- [ ] Enter payment info
- [ ] **WAIT FOR EMAIL** (takes 5-30 minutes)
- [ ] **SAVE IP address, username, password from email**

### Domain Name (Optional, $1-15/year)
- [ ] Go to https://www.namecheap.com
- [ ] Search for your domain name
- [ ] Choose one that's available
- [ ] Click "Add to cart"
- [ ] Complete checkout
- [ ] **SAVE YOUR domain name**

---

## PHASE 2: COLLECT YOUR CREDENTIALS (5 minutes)

Create a text file and write down:

```
GITHUB:
  Username: _______________________
  Email: _______________________
  Password: _______________________

CLAUDE API:
  API Key: sk-ant-api03-_______________________

LINKEDIN:
  Email: _______________________
  Password: _______________________

HOSTINGER:
  IP Address: _______________________
  Username: root
  Password: _______________________

DOMAIN (Optional):
  Name: _______________________

Save this file! You'll need it.
```

- [ ] GitHub credentials saved
- [ ] Claude API key saved
- [ ] LinkedIn credentials saved
- [ ] Hostinger credentials saved
- [ ] Domain name saved (if applicable)

**SECURITY:** Keep this file private! Don't share these credentials!

---

## PHASE 3: GITHUB SETUP (15 minutes)

### Copy the Project to Your GitHub Account
- [ ] Go to https://github.com/username/apex-job (your instructor provides this)
- [ ] Click the gray "Fork" button (top right)
- [ ] Wait for it to complete
- [ ] You should see YOUR username in the URL
- [ ] Click the green "Code" button
- [ ] Copy the HTTPS URL
- [ ] **SAVE THE GitHub repository URL**

Example URL: `https://github.com/YOUR-USERNAME/apex-job.git`

---

## PHASE 4: CONNECT TO YOUR SERVER (10 minutes)

### Windows Users Only:
- [ ] Download PuTTY from https://www.putty.org/
- [ ] Save putty.exe
- [ ] Double-click to open it

### All Users - Connect:
- [ ] Open PuTTY (Windows) or Terminal (Mac/Linux)
- [ ] Enter your Hostinger IP address
- [ ] Port: 22
- [ ] Click "Open" or press Enter
- [ ] Username: root
- [ ] Password: (from your Hostinger email)
- [ ] You see: `root@vps-123:~#`
- [ ] ✅ You're connected!

---

## PHASE 5: DEPLOY THE SYSTEM (20 minutes)

### Copy-Paste the Deployment Command:
- [ ] Replace `YOUR-USERNAME` with your GitHub username
- [ ] Copy this full command:
```bash
cd /tmp && wget https://raw.githubusercontent.com/YOUR-USERNAME/apex-job/main/deploy.sh && bash deploy.sh
```
- [ ] Right-click in the SSH window and paste
- [ ] Press Enter
- [ ] **LET IT RUN** (10-15 minutes, lots of text scrolling)
- [ ] Don't interrupt it!

### When Asked to Edit .env:
- [ ] Find these lines:
  - `ANTHROPIC_API_KEY=sk-ant-api03-your-key-here`
  - `LINKEDIN_EMAIL=your-email@gmail.com`
  - `LINKEDIN_PASSWORD=your-password`
- [ ] Delete the example text
- [ ] Type YOUR actual credentials (from your credentials file)
- [ ] Press: Ctrl + X
- [ ] Press: Y (for Yes)
- [ ] Press: Enter
- [ ] Back in SSH, press Enter

### Deployment Complete:
- [ ] You see "DEPLOYMENT COMPLETE!"
- [ ] ✅ Your system is installed!

---

## PHASE 6: ACCESS YOUR DASHBOARD (5 minutes)

### Open Your Dashboard:
- [ ] Open a web browser
- [ ] In the address bar, type:
  `http://YOUR-IP-ADDRESS:8000`
  - Replace YOUR-IP-ADDRESS with your Hostinger IP
  - Example: `http://123.45.67.89:8000`
- [ ] Press Enter
- [ ] You see the APEX Job dashboard
- [ ] ✅ It's working!

---

## PHASE 7: RUN YOUR FIRST JOB SEARCH (10 minutes)

### Back in Your SSH Window:

#### Discover Jobs:
- [ ] Type: `cd /opt/apex-job && source venv/bin/activate && python main.py discover`
- [ ] Press Enter
- [ ] Wait 5 minutes (lots of text)
- [ ] You see: "Total discovered: XXX jobs"
- [ ] ✅ Jobs discovered!

#### Score the Jobs:
- [ ] Type: `python main.py match --batch 50`
- [ ] Press Enter
- [ ] Wait a few minutes
- [ ] ✅ Jobs scored!

#### Refresh Your Dashboard:
- [ ] Go back to your browser
- [ ] Press F5 (refresh)
- [ ] You see all your jobs with scores!
- [ ] ✅ Dashboard working!

---

## PHASE 8: APPLY TO TOP JOBS (10 minutes)

### In Your SSH Window:
- [ ] Type: `python main.py apply`
- [ ] Press Enter
- [ ] Wait 5-10 minutes
- [ ] You see applications being submitted

### Check Your Dashboard:
- [ ] Go back to browser
- [ ] Click "Applications"
- [ ] You see jobs you've applied to
- [ ] Status shows: "Applied"
- [ ] ✅ Applications submitted!

---

## PHASE 9: SET UP DAILY AUTOMATION (5 minutes)

### In Your SSH Window:
- [ ] Type: `python /opt/apex-job/main.py schedule`
- [ ] Press Enter
- [ ] You see: "Scheduler started"
- [ ] This runs 24/7 in the background
- [ ] ✅ Daily automation enabled!

**To stop it later:** Press Ctrl + C

---

## PHASE 10: ONGOING MONITORING

### Every Day:
- [ ] Check your dashboard at `http://YOUR-IP:8000`
- [ ] Look for new applications
- [ ] Check email for notifications

### Weekly:
- [ ] SSH into your server
- [ ] Type: `python /opt/apex-job/main.py status`
- [ ] See how many jobs you've applied to
- [ ] See if you've got any interviews!

---

## DONE! ✅

If you've checked everything above, you're finished!

Your APEX Job system is now:
- ✅ Running on a real server
- ✅ Discovering jobs automatically
- ✅ Scoring them
- ✅ Applying to the best ones
- ✅ Working 24/7

---

## IF SOMETHING DOESN'T WORK

### Problem 1: Can't connect to server
- [ ] Check IP address is correct
- [ ] Check Hostinger server is powered on
- [ ] Wait 5 minutes
- [ ] Try again

### Problem 2: Dashboard won't load
- [ ] Try different browser
- [ ] Clear browser cache (Ctrl+Shift+Delete)
- [ ] In SSH, type: `systemctl restart apex-api`
- [ ] Wait 30 seconds
- [ ] Try again

### Problem 3: Jobs aren't being found
- [ ] Check credentials (LinkedIn, Claude API)
- [ ] Make sure APIs are working
- [ ] Check logs: `journalctl -u apex-api -f`

### Problem 4: See error messages
- [ ] Write down the error
- [ ] Check logs: `journalctl -u apex-api -n 50`
- [ ] Search Google for the error
- [ ] Contact your instructor

---

## QUICK REFERENCE

```
Connect to Server:
  PuTTY (Windows) → IP → root → password

Run Searches:
  cd /opt/apex-job && source venv/bin/activate
  python main.py discover
  python main.py match

Apply to Jobs:
  python main.py apply

Check Status:
  python main.py status

View Logs:
  journalctl -u apex-api -f

Restart Services:
  systemctl restart apex-api

Access Dashboard:
  http://YOUR-IP:8000
```

---

**ESTIMATED TIME:**
- Setup: 1-2 hours
- Monthly maintenance: 5 minutes
- Applications run: 100% automatic!

**Questions? See the BEGINNER_GUIDE.md for detailed explanations!**
