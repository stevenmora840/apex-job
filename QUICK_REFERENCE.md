# APEX Job - Quick Reference Card

## PHASE 1: SIGN UP FOR STUFF (30 min)

| What | Where | What You Get | Cost |
|------|-------|--------------|------|
| **GitHub** | github.com | Account to store code | FREE |
| **Claude API** | console.anthropic.com | AI for cover letters | FREE + $1-5/month |
| **Hostinger VPS** | hostinger.com/vps | Your server in cloud | $4-6/month |
| **Domain** (optional) | namecheap.com | Your own website | $1-15/year |

---

## PHASE 2: SAVE YOUR PASSWORDS

Create a text file and save these:

```
GitHub Username: _______
GitHub Password: _______

Claude API Key: sk-ant-api03-_______

LinkedIn Email: _______
LinkedIn Password: _______

Hostinger IP: _______
Hostinger Username: root
Hostinger Password: _______
```

**KEEP THIS FILE SAFE!** 🔐

---

## PHASE 3: GITHUB (15 min)

```
1. Go to github.com/username/apex-job (given by instructor)
2. Click "Fork" button
3. Click green "Code" button
4. Copy the HTTPS URL
5. Save the URL
```

---

## PHASE 4: CONNECT TO SERVER (10 min)

### Windows:
1. Download PuTTY from putty.org
2. Enter your IP address
3. Click Open
4. Username: root
5. Password: (from email)

### Mac/Linux:
1. Open Terminal
2. Type: `ssh root@YOUR-IP`
3. Password: (from email)

---

## PHASE 5: DEPLOY (20 min)

**Copy and paste this (replace YOUR-USERNAME):**

```bash
cd /tmp && wget https://raw.githubusercontent.com/YOUR-USERNAME/apex-job/main/deploy.sh && bash deploy.sh
```

Then press Enter and **wait 15 minutes**.

When prompted, add your credentials and save.

---

## PHASE 6: ACCESS DASHBOARD (5 min)

Open your browser and go to:

```
http://YOUR-IP-ADDRESS:8000
```

Example: `http://123.45.67.89:8000`

---

## PHASE 7: SEARCH FOR JOBS (10 min)

In your SSH window:

```bash
cd /opt/apex-job && source venv/bin/activate && python main.py discover
```

Wait 5 minutes.

Then:
```bash
python main.py match --batch 50
```

Wait a few minutes. Refresh your dashboard browser!

---

## PHASE 8: APPLY TO JOBS (10 min)

```bash
python main.py apply
```

Check your dashboard for applications!

---

## PHASE 9: AUTOMATE (5 min)

```bash
python /opt/apex-job/main.py schedule
```

Leave this running. It discovers and applies to jobs automatically!

---

## DAILY/WEEKLY TASKS

### Every Day:
- Check dashboard: `http://YOUR-IP:8000`
- Check email for notifications

### Weekly:
- SSH to server
- Type: `python /opt/apex-job/main.py status`
- See your stats!

---

## EMERGENCY COMMANDS

| Problem | Command |
|---------|---------|
| Dashboard won't load | `systemctl restart apex-api` |
| See server issues | `journalctl -u apex-api -f` |
| Stop background job search | `Ctrl + C` in SSH |
| Restart background search | `python /opt/apex-job/main.py schedule` |
| Stop all services | `systemctl stop apex-api` |
| Start all services | `systemctl start apex-api` |

---

## SUPPORT

**If something breaks:**

1. Check the error message
2. Google the error
3. Check logs: `journalctl -u apex-api -f`
4. Contact your instructor
5. See BEGINNER_GUIDE.md for detailed help

---

## SUCCESS SIGNS

✅ You see the dashboard  
✅ Jobs appear with scores  
✅ You can apply to jobs  
✅ Applications show in dashboard  
✅ Scheduler is running  

**You're done!** 🎉

---

## TOTAL TIME

- First setup: 1-2 hours
- Daily work: 5 minutes
- Applications run: 100% automatic!

---

## KEEP THIS SAFE

**Don't share:**
- Your IP address publicly
- Your API keys
- Your passwords
- Your credentials file

---

## COSTS

| Item | Cost |
|------|------|
| Hostinger VPS | $4-6/month |
| Claude API | $1-5/month |
| Domain (optional) | $1-15/year |
| **TOTAL** | **$5-20/month** |

---

## DASHBOARD URL REFERENCE

```
Main Dashboard:     http://YOUR-IP:8000
API Docs:          http://YOUR-IP:8000/docs
With domain:       https://your-domain.com
```

Replace YOUR-IP with your actual IP address!

---

## COMMON MISTAKES

❌ Forgetting IP address - SAVE IT!  
❌ Sharing passwords - DON'T!  
❌ Stopping deployment early - LET IT FINISH!  
❌ Wrong credentials - COPY CAREFULLY!  
❌ Forgetting to save .env - SAVE IT!

---

## YOU'VE GOT THIS! 💪

Follow the BEGINNER_GUIDE.md for detailed steps.
Use this card for quick reference.
Ask for help if stuck!

**Questions? Contact your instructor or check BEGINNER_GUIDE.md**
