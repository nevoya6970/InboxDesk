# Connecting the mailbox (Microsoft 365)

The app reads the mailbox through the Microsoft Graph API. It is **read-only**: mails are not
marked as read, moved or deleted.

## 1. Register an app in Azure (needs an Entra ID / M365 admin)

1. https://entra.microsoft.com -> **App registrations** -> **New registration**
   - Name: `InboxDesk`, single tenant, no redirect URI.
2. From the Overview page copy **Directory (tenant) ID** and **Application (client) ID**.
3. **Certificates & secrets**, either:
   - **Certificate (recommended)**: create a key pair and upload the public certificate:
     ```bash
     mkdir -p certs
     openssl req -x509 -newkey rsa:2048 -nodes -days 730 -subj "/CN=inboxdesk-graph" \
       -keyout certs/graph.key -out certs/graph.crt
     ```
     Upload `certs/graph.crt`. The backend container mounts `./certs` read-only and finds
     `graph.key` / `graph.crt` there; the thumbprint is computed automatically.
   - **Client secret**: **New client secret** -> copy the **Value** right away (it is shown only once)
     into `MS_CLIENT_SECRET`. Note its expiry date - you must create a new one before then.

   Either way, keep `certs/` and `.env` out of git (they are in `.gitignore`).
4. **API permissions** -> **Add a permission** -> **Microsoft Graph** -> **Application permissions**
   -> `Mail.Read` -> then **Grant admin consent**.

## 2. (Strongly recommended) Limit the app to just this mailbox

`Mail.Read` as an application permission can read *every* mailbox in the tenant. Restrict it with an
Application Access Policy, in Exchange Online PowerShell:

```powershell
New-DistributionGroup -Name "InboxDesk-App-Mailboxes" -Type Security -PrimarySmtpAddress inboxdesk-app@yourcompany.com
Add-DistributionGroupMember -Identity "InboxDesk-App-Mailboxes" -Member helpdesk@yourcompany.com
New-ApplicationAccessPolicy -AppId <CLIENT_ID> -PolicyScopeGroupId inboxdesk-app@yourcompany.com `
  -AccessRight RestrictAccess -Description "InboxDesk"
Test-ApplicationAccessPolicy -Identity helpdesk@yourcompany.com -AppId <CLIENT_ID>
```

(The policy can take up to ~30 minutes to take effect.)

## 3. Configure the app

```bash
cp .env.example .env
nano .env        # fill in tenant id, client id, secret (or certificate), mailbox address
docker compose up -d --build
```

Open the app -> **Config** shows the mailbox status, with a **Verifică acum** button.
Check the logs with `docker compose logs -f backend`.
