# AWS Billing & Security Safety Guide (For Students)

> **Important:** WarmConnect runs **100% locally using JSON files by default**. You do **not** need an AWS account, credit card, or paid cloud service to run or demonstrate this project.
>
> Read this entire guide **before** creating any AWS resource.

I cannot check or modify your AWS Billing account for you. Follow these manual steps yourself in the AWS Management Console.

---

## 1. Check Whether Your AWS Account Is on a Free or Paid Plan

1. Sign in to the [AWS Management Console](https://console.aws.amazon.com/).
2. Click your **account name** (top-right corner) and choose **Billing and Cost Management** (or search for **Billing** in the top search bar).
3. In the left navigation menu, open **Account** / **Free Tier** / **Billing Home**.
4. Check your plan details (for newer accounts, AWS may show whether you are on a **Free account plan** or a **Paid account plan**, along with plan expiry or upgrade status).
5. Note that **account types and Free Tier rules change over time** — always rely on what your own Billing Console shows rather than older blog posts or videos.

---

## 2. Check Available AWS Credits and Their Expiry Dates

1. In **Billing and Cost Management**, click **Credits** in the left menu.
2. Check:
   - **Remaining balance** (in USD).
   - **Expiration date** (credits expire automatically on that date).
   - **Eligible services** (some credits only cover specific services or regions).
3. Remember: once credits run out or expire, eligible usage can start being charged to your payment method if your account is on a Paid plan.

---

## 3. Check Current Charges and Service Usage

1. Go to **Billing and Cost Management → Bills**.
2. Select the current month to inspect **Charges by service**.
3. Open **Cost Explorer** (if enabled) or **Free Tier** to review day-by-day usage and see which AWS Regions have active usage.
4. Keep an eye on **total estimated charges** even during a hackathon — billing data can take several hours (sometimes up to 24 hours) to update.

---

## 4. Enable AWS Free Tier Usage Alerts (If Available)

1. Open **Billing and Cost Management → Billing Preferences**.
2. Look for **Alert preferences**.
3. Check the option to **Receive AWS Free Tier alerts** (if shown for your account type — some newer credit-based Free plans may display different alert options).
4. Enter an email address you check regularly and click **Save preferences**.
5. Also consider checking **Receive PDF Invoice By Email** so monthly statements are easy to review.

---

## 5. Create an AWS Budget With a Low Alert Threshold (e.g., $1)

1. Go to **Billing and Cost Management → Budgets**.
2. Click **Create budget**.
3. Choose **Customize (advanced)** → **Cost budget** (or **Use a template → Zero spend budget / Monthly cost budget** if shown).
4. Set:
   - **Budget name:** `WarmConnect-Student-Safety-1USD`
   - **Period:** Monthly
   - **Budget amount:** `1.00` USD (a very low warning threshold)
5. Add alert thresholds such as:
   - Alert at **50%** of budgeted amount (`$0.50` actual spend)
   - Alert at **80%** of budgeted amount (`$0.80` actual spend)
   - Alert at **100%** of forecasted amount (`$1.00` forecasted spend)
6. Enter your email address under **Email recipients**.
7. Review and click **Create budget**.
8. **Optional bonus:** Create a second **Zero spend budget** (alerting as soon as usage exceeds `$0.01`).

> **Warning:** AWS Budgets **send email alerts** — they are **NOT** guaranteed hard spending caps! Even after an alert email arrives, running resources can continue generating charges until you stop or delete them yourself. (Because billing data updates with a delay, you can still incur charges above the threshold before you react.)

---

## 6. Check DynamoDB Pricing & Eligibility Before Creating Tables

Do **not** assume any AWS service is completely free forever. Pricing and free allowances depend on:
- Your AWS account age and plan (Free vs. Paid / credit-based plan).
- Your selected AWS Region (for example, `ap-south-1` Mumbai vs. `us-east-1`).
- Billing mode (**On-Demand `PAY_PER_REQUEST`** vs. **Provisioned capacity**).
- Storage size, backups, point-in-time recovery, and extra features like streams or global tables.

Before creating WarmConnect's two optional DynamoDB tables (`WarmConnectRequests` and `WarmConnectDonations`), check the official [Amazon DynamoDB Pricing](https://aws.amazon.com/dynamodb/pricing/) page and your **Free Tier** / **Credits** dashboard.

### Cost-Saving Tips If You Try DynamoDB
- Use **On-Demand (`PAY_PER_REQUEST`)** only for tiny student test workloads, **or** verify whether Provisioned Free Tier allowances apply to your account before choosing.
- Keep **Point-in-time recovery (PITR)**, **DynamoDB Streams**, and **Global Tables** turned **OFF** for a hackathon demo.
- **Do NOT** spin up EC2 instances, NAT Gateways, RDS databases, Load Balancers, or paid AI APIs for this project — WarmConnect does not need any of them.

---

## 7. Check for Active Resources and Delete What You No Longer Need

After your hackathon demo, clean up any AWS resources you created:

1. Open **Amazon DynamoDB → Tables** in **every Region** you used (check the Region dropdown at top-right).
2. Select `WarmConnectRequests` → **Delete** (confirm deletion).
3. Select `WarmConnectDonations` → **Delete** (confirm deletion).
4. Open **Resource Explorer** or **Tag Editor** (or check **Billing → Bills** a couple of days later) to confirm no unexpected resources remain running.
5. Also remove any temporary IAM access keys you created for local testing under **IAM → Users → Security credentials**.

---

## 8. Never Commit AWS Credentials to GitHub

Leaked AWS access keys on public GitHub repositories are scanned by automated bots within seconds and can lead to huge unauthorized bills.

Follow these rules **every time**:
- **Never** paste `AWS_ACCESS_KEY_ID` or `AWS_SECRET_ACCESS_KEY` into Python files (`app.py`, `config.py`, etc.).
- **Never** commit `.env`, `.aws/credentials`, or `.streamlit/secrets.toml` to Git.
- Verify `.gitignore` includes `.env`, `.env.*` (except `.env.example`), `.aws/`, and `credentials`.
- Use `aws configure` locally or temporary IAM credentials/roles instead of hardcoding secrets.
- Before running `git push`, always review what is staged:
  ```powershell
  git status
  git diff --cached
  ```
- If you ever accidentally commit a key, **immediately deactivate and delete that key in AWS IAM** — deleting the commit alone is not enough!

---

## Quick Safety Summary

| Precaution | Status in WarmConnect |
| :--- | :--- |
| Local default with no AWS account needed | Enabled (`STORAGE_BACKEND=json`) |
| Automatic AWS resource creation | **Disabled** (manual opt-in only) |
| EC2 / NAT Gateway / Paid AI APIs | **Not used** |
| Hardcoded AWS credentials | **None** |
| Honest backend status badge in UI | Enabled (warns if DynamoDB is disconnected) |
| Billing alerts configured by student | **Action required manually above** |
