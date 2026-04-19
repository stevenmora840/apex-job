# APEX Job - Complete Beginner's Guide
## From Zero to Running on Your Own Server (Non-Technical Users)

---

## PART 0: What You're About to Do

**In Plain English:**

You're going to set up a fully automated job application system that:
1. Searches for jobs on LinkedIn and other job sites
2. Rates each job based on how good it is for you
3. Automatically applies to your top-matched jobs
4. Sends you email notifications
5. All runs on a server "in the cloud" (Hostinger)

**Timeline:** About 1-2 hours total, mostly waiting for things to install

**Technical Skills Needed:** None. Just ability to:
- Click buttons on websites
- Copy-paste text
- Follow instructions

---

## PART 1: Get the Tools You Need (30 minutes)

### Step 1.1: Create a GitHub Account (Free)

**What is GitHub?** It's a place to store code online. Think of it like Google Drive for programmers.

**How to create one:**

1. Go to https://github.com
2. Click the green "Sign up" button (top right)
3. Enter your email address
4. Create a password (write it down!)
5. Choose username (anything you want)
6. Click "Create account"
7. Complete the verification (GitHub will send you an email)
8. Verify your email address by clicking the link in the email

**You now have:** A GitHub account

---

### Step 1.2: Get Your Claude API Key (Free Trial Available)

**What is Claude?** It's an AI assistant that will write personalized cover letters and score jobs for you.

**How to get API key:**

1. Go to https://console.anthropic.com/
2. Click "Sign up" (if you don't have an account)
   - Use your email
   - Create password
   - Verify email
3. After signing in, click "API keys" in the left menu
4. Click "Create Key"
5. Copy the key that appears (starts with `sk-ant-api03-`)
6. **Save it somewhere safe** (notepad file, password manager, etc.)
   - This is SECRET - don't share it
   - You'll need it later

**Cost:** 
- Free credits to start ($5)
- Then ~$1-5/month for normal use

**You now have:** Your Claude API key

---

### Step 1.3: Get Hostinger VPS Account ($4-6/month)

**What is Hostinger?** It's a company that runs computers "in the cloud." You're renting space on their computer to run your job application system 24/7.

**VPS means:** "Virtual Private Server" - basically a computer you rent

**How to get it:**

1. Go to https://www.hostinger.com/vps
2. Click "Get Started" or choose a VPS plan
3. Choose the cheapest option first (2GB RAM is fine)
   - Location: Choose closest to you (or "United States")
4. Click "Order Now"
5. Create account:
   - Email address
   - Password
   - Name
6. Enter payment info (credit card)
7. Complete purchase
8. **Wait for email** - Hostinger will send you:
   - IP Address (looks like: `123.45.67.89`)
   - Username (usually `root`)
   - Password
   - Connection details

**Save this information** in a notepad file - you'll need it soon!

**You now have:** A server "in the cloud"

---

### Step 1.4: Get a Domain Name (Optional, $1-15/year)

**What is a domain?** It's a website address like `apex-jobs.com` instead of using an IP address.

**Is it required?** No. You can use your IP address instead. Skip this if not interested.

**If you want one:**

1. Go to https://www.namecheap.com (cheap and popular)
2. Search for your domain name at the top
3. Choose one that's available
4. Click "Add to cart"
5. Complete checkout
6. **Write down the domain name** - you'll set it up later

**You now have:** (Optional) A domain name

---

## PART 2: Prepare Your Credentials (15 minutes)

Create a text file on your computer and gather these credentials. You'll use them during setup.

### Information You Need to Collect:

```
=== YOUR CREDENTIALS ===

GitHub:
  - GitHub Username: ___________________
  - GitHub Email: ___________________
  - GitHub Password: ___________________

Claude API:
  - API Key: sk-ant-api03-___________________

LinkedIn:
  - Email: ___________________
  - Password: ___________________

Hostinger VPS:
  - IP Address: 123.45.67.89
  - Username: root
  - Password: ___________________
  - (or copy from welcome email)

Domain (Optional):
  - Domain name: ___________________

Save this file somewhere safe!
```

**Important:** Keep this file private - don't share these credentials with anyone!

---

## PART 3: Set Up Your Code on GitHub (20 minutes)

**What we're doing:** Uploading the job application system to GitHub so your VPS can download it.

### Step 3.1: Fork (Copy) the APEX Job Project

1. Go to the GitHub repository (your instructor will give you the link)
   - Example: `https://github.com/username/apex-job`

2. Click the "Fork" button (top right, near "Star")
   - This makes a copy in your GitHub account

3. Wait for it to complete (takes a few seconds)

4. You'll see the page change to show YOUR copy

**You now have:** Your own copy of the job application system on GitHub

### Step 3.2: Get Your Repository URL

1. You should see a green "Code" button
2. Click it
3. Copy the HTTPS URL (it will be highlighted)
   - Looks like: `https://github.com/YOUR-USERNAME/apex-job.git`
4. Save this URL in your credentials file

**You now have:** The URL where GitHub stores your code

---

## PART 4: Connect to Your Server (10 minutes)

**What we're doing:** Opening a connection to your Hostinger server so you can type commands.

### Step 4.1: Download SSH Client (Windows Users)

**What is SSH?** It's a secure way to control your server from your computer.

**For Windows:**
1. Go to https://www.putty.org/
2. Download "putty.exe" (the simplest option)
3. Save it anywhere (Desktop is fine)
4. Double-click it to open

**For Mac/Linux:**
- Built-in! Just open "Terminal" app

### Step 4.2: Connect to Your Server

**Using PuTTY (Windows):**

1. Open PuTTY
2. You'll see a "Host Name" field
3. Enter your Hostinger IP address (from your email)
   - Example: `123.45.67.89`
4. Port should be `22` (already filled)
5. Click "Open"
6. You'll be asked for username
   - Type: `root`
   - Press Enter
7. You'll be asked for password
   - Type your Hostinger password
   - Note: Nothing will appear as you type (normal!)
   - Press Enter

You should see text like:
```
root@vps-123:~#
```

**Using Terminal (Mac/Linux):**

1. Open Terminal app
2. Type: `ssh root@123.45.67.89`
   - Replace `123.45.67.89` with your IP
3. Press Enter
4. Type your Hostinger password when asked
5. Press Enter

**Success!** You're now connected to your server!

---

## PART 5: Deploy Your System (15-20 minutes)

**What we're doing:** Installing everything on your server automatically.

### Step 5.1: Copy-Paste the Magic Command

In your SSH window, copy and paste this entire command:

```bash
cd /tmp && wget https://raw.githubusercontent.com/YOUR-USERNAME/apex-job/main/deploy.sh && bash deploy.sh
```

**Important:** Replace `YOUR-USERNAME` with your actual GitHub username!

Then press Enter.

**What happens:**
- Lots of text will scroll by
- The script will download and run automatically
- This will take 10-15 minutes
- Your cursor might seem frozen - **don't interrupt it**
- Let it run to completion

**You'll see:**
```
[1/10] Updating system packages...
[2/10] Creating application directory...
[3/10] Cloning repository...
... (more text) ...
[10/10] Starting services...
```

### Step 5.2: Configure Your Credentials

When the script finishes, it will ask you to edit a file called `.env`.

It will say: *"Press ENTER after editing .env, or Ctrl+C to exit"*

**You need to add your credentials:**

1. The editor will open automatically (nano)
2. You'll see lots of lines with settings
3. Find these lines:
   ```
   ANTHROPIC_API_KEY=sk-ant-api03-your-key-here
   LINKEDIN_EMAIL=your-email@gmail.com
   LINKEDIN_PASSWORD=your-password
   ```

4. Replace the example values with YOUR actual values:
   - Delete `sk-ant-api03-your-key-here` and type your Claude API key
   - Delete `your-email@gmail.com` and type your LinkedIn email
   - Delete `your-password` and type your LinkedIn password

5. **Save the file:**
   - Press: `Ctrl + X`
   - Press: `Y` (for Yes)
   - Press: `Enter`

6. Return to the script and press Enter

**Important:** Don't share these credentials! They give access to your accounts.

### Step 5.3: Wait for Completion

The script will finish with a message like:

```
====================================
DEPLOYMENT COMPLETE!
====================================

Next Steps:
1. Update your domain name: ...
2. Setup SSL certificate: ...
```

**Congratulations!** Your system is now running!

---

## PART 6: Access Your Job Application System (5 minutes)

### Step 6.1: Open Your Dashboard

1. Open your web browser (Chrome, Firefox, Safari, Edge)
2. In the address bar, type:
   ```
   http://YOUR-IP-ADDRESS:8000
   ```
   - Replace `YOUR-IP-ADDRESS` with your Hostinger IP
   - Example: `http://123.45.67.89:8000`

3. Press Enter

**You should see:** A dashboard with a purple header that says "APEX Job"

**Congratulations!** Your system is running!

### Step 6.2: Explore the Dashboard

You'll see:
- **Dashboard** - Overview of your job applications
- **Jobs** - All discovered jobs
- **Applications** - Jobs you've applied to
- **Settings** - Configuration options

---

## PART 7: Run Your First Job Search (10 minutes)

**What we're doing:** Tell the system to search for jobs and score them.

### Step 7.1: Open a New SSH Connection

1. Open PuTTY again (or Terminal if Mac/Linux)
2. Connect to your server (same as before)

### Step 7.2: Discover Jobs

Type this command (copy-paste it):

```bash
cd /opt/apex-job && source venv/bin/activate && python main.py discover
```

Press Enter.

**What happens:**
- The system searches LinkedIn, Indeed, and other job sites
- It finds jobs matching your profile
- Takes 2-5 minutes
- You'll see text like:
  ```
  Discovering jobs...
  LinkedIn: Found 45 jobs
  Indeed: Found 38 jobs
  ...
  Total discovered: 136 jobs
  ```

### Step 7.3: Score the Jobs

Type this command:

```bash
python main.py match --batch 50
```

Press Enter.

**What happens:**
- The AI (Claude) scores each job (0-100)
- Takes a few minutes
- Scores based on your profile
- You'll see:
  ```
  Scoring jobs...
  Job 1: 62 points
  Job 2: 45 points
  ...
  ```

### Step 7.4: Check Your Dashboard

1. Go back to your browser
2. Refresh the page (F5)
3. You'll see all the discovered jobs and their scores!

---

## PART 8: Apply to Top Jobs (10 minutes)

**What we're doing:** Have the system apply to your best-matched jobs.

### Step 8.1: In Your SSH Window

Type:

```bash
python main.py apply
```

Press Enter.

**What happens:**
- The system opens LinkedIn
- Finds your top jobs
- Generates personalized cover letters
- Applies to jobs automatically
- Takes 5-10 minutes

### Step 8.2: Check Applications

Back in your browser dashboard:
- Click "Applications"
- You'll see all submitted applications
- Status: "Applied", "Pending", "Response", etc.

---

## PART 9: Set Up Automatic Daily Searches (5 minutes)

**What we're doing:** Make the system automatically search for jobs every day.

### Step 9.1: In Your SSH Window

Type:

```bash
python /opt/apex-job/main.py schedule
```

Press Enter.

**What happens:**
- The scheduler starts running in the background
- Every day, it will:
  - Search for new jobs
  - Score them
  - Send you email notifications
- This runs 24/7

**To stop it later:** Press `Ctrl + C`

---

## PART 10: Monitor Your Applications (Ongoing)

**Every day:**

1. Go to your dashboard: `http://YOUR-IP:8000`
2. Check for new applications
3. Check email for notifications
4. Click on applications to see details

**To manually check status:**

In SSH, type:

```bash
python /opt/apex-job/main.py status
```

You'll see:
```
Total Discovered: 150
Total Applied: 25
Responses: 3
Interviews Scheduled: 1
```

---

## TROUBLESHOOTING - Common Problems

### Problem: "Cannot connect to server"

**Solution:**
1. Double-check your IP address (from Hostinger email)
2. Make sure Hostinger server is running (check Hostinger dashboard)
3. Try waiting 5 minutes (sometimes takes time to start)
4. Restart: Go to Hostinger dashboard → Click "Reboot"

### Problem: "Dashboard won't load"

**Solution:**
1. Try a different browser
2. Clear browser cache (Ctrl+Shift+Delete)
3. In SSH window, type:
   ```bash
   systemctl restart apex-api
   ```
4. Wait 30 seconds and try again

### Problem: "Jobs aren't being discovered"

**Solution:**
1. Check API key is correct:
   ```bash
   cat /opt/apex-job/.env | grep ANTHROPIC
   ```
2. Check LinkedIn credentials:
   ```bash
   cat /opt/apex-job/.env | grep LINKEDIN
   ```
3. If wrong, edit:
   ```bash
   nano /opt/apex-job/.env
   ```
   Fix the values, save (Ctrl+X, Y, Enter)

### Problem: "I see error messages"

**Solution:**
1. Read the error message carefully
2. Write down the error
3. Check the logs:
   ```bash
   journalctl -u apex-api -n 50
   ```
4. This shows you what went wrong

---

## FAQ - Frequently Asked Questions

**Q: Is it safe to share my credentials?**
A: NO! Never share your Claude API key or LinkedIn password. Treat them like passwords.

**Q: How much will this cost?**
A: 
- Hostinger VPS: $3-6/month
- Claude API: $1-5/month
- Domain (optional): $1-15/year
- **Total: ~$5-20/month**

**Q: Can I stop the system?**
A: Yes! Type:
```bash
systemctl stop apex-api
systemctl stop apex-scheduler
```

**Q: Can I restart it?**
A: Yes! Type:
```bash
systemctl start apex-api
systemctl start apex-scheduler
```

**Q: Where are my job applications stored?**
A: In your dashboard at `http://YOUR-IP:8000`

**Q: Can I delete applications?**
A: Yes, from the dashboard, but they stay recorded in the system.

**Q: What if I get too many applications?**
A: Change the scoring threshold in Settings on the dashboard.

---

## IMPORTANT SECURITY TIPS

1. **Never share your credentials** - they give access to your accounts

2. **Keep your IP address private** - don't post it publicly

3. **Update your passwords regularly** - especially for LinkedIn

4. **Back up important data:**
   ```bash
   cp /opt/apex-job/data/apex_job.db /opt/apex-job/data/apex_job.db.backup
   ```

5. **Check logs regularly** for any suspicious activity:
   ```bash
   journalctl -u apex-api -f
   ```

---

## NEXT STEPS - WHAT TO DO NOW

1. ✅ Create GitHub account (Part 1.1)
2. ✅ Get Claude API key (Part 1.2)
3. ✅ Get Hostinger VPS (Part 1.3)
4. ✅ Get domain name (Part 1.4 - optional)
5. ✅ Collect credentials (Part 2)
6. ✅ Upload code to GitHub (Part 3)
7. ✅ Connect to server (Part 4)
8. ✅ Run deployment (Part 5)
9. ✅ Access dashboard (Part 6)
10. ✅ Run first search (Part 7)
11. ✅ Apply to jobs (Part 8)
12. ✅ Set up automation (Part 9)
13. ✅ Monitor applications (Part 10)

---

## GETTING HELP

If you get stuck:

1. **Check the troubleshooting section above** (Part 10)
2. **Read error messages carefully** - they usually tell you what's wrong
3. **Check logs:**
   ```bash
   journalctl -u apex-api -f
   ```
4. **Ask an experienced user** or your instructor

---

## SUCCESS CHECKLIST

✅ All of these should be TRUE after completing this guide:

- [ ] I can log into my Hostinger VPS
- [ ] My APEX Job dashboard loads at `http://my-ip:8000`
- [ ] I've discovered at least 50 jobs
- [ ] I've scored those jobs
- [ ] I've applied to at least 5 jobs
- [ ] I see applications in my dashboard
- [ ] The scheduler is running in the background
- [ ] I understand how to check my status

**If all checkboxes are true: YOU'RE DONE! 🎉**

Your fully automated job application system is now running 24/7!

---

## Congratulations!

You now have a professional-grade job application system running on a real cloud server!

This system will:
- ✅ Search for jobs automatically
- ✅ Score them based on your profile
- ✅ Generate personalized cover letters
- ✅ Apply automatically
- ✅ Send you notifications
- ✅ Track all applications

All while you sleep! 😴

---

**Questions? Issues? Check the troubleshooting section above or contact your instructor.**
