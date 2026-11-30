# Slack live demo — FollowThrough

Goal: while presenting as the **FollowThrough** Slack account, show:
1. A summary in `#team-followthrough`
2. DMs to owners with **Accept / Decline / Done / Need more time / Help me with this**

## A. One-time Slack app setup (~5 min)

1. https://api.slack.com/apps → **Create New App** → From scratch  
   Name: `FollowThrough` · pick your demo workspace
2. **Incoming Webhooks** → On → **Add New Webhook** → channel `#team-followthrough`  
   Copy the URL.
3. **OAuth & Permissions** → Bot Token Scopes:
   - `chat:write`
   - `chat:write.public`
   - `im:write`
   - `users:read`
   - `users:read.email`
4. **Install to Workspace** → copy **Bot User OAuth Token** (`xoxb-…`)
5. In Slack: create `#team-followthrough`, `/invite @FollowThrough`
6. Copy each member’s Slack user ID (profile → ⋯ → Copy member ID) into  
   `sample_data/members.json` (`slack_user_id`) **or** the Slack tab map in the UI.

Demo members: **Priya, Amit, Sara, Noah**.

## B. Separate chats per person (what you want for the pitch)

**Webhook alone** posts everything into one channel (what you saw).  
**Bot token + user IDs** opens real DMs: Apps → **FollowThrough** → separate chat per teammate.

1. `./run.sh` → http://127.0.0.1:8765 → **Slack**
2. Paste webhook (channel summary) → **Save** → **Send test**
3. Paste **Bot token** `xoxb-…`
4. Map each name to a real Slack member ID in `sample_data/members.json` **or** the email map box:
   ```json
   {"priya@startup.example":"U0…","amit@startup.example":"U0…","sara@startup.example":"U0…","noah@startup.example":"U0…"}
   ```
   Tip for a solo demo workspace: map all four emails to *your* user ID — you’ll get four DM bursts in the FollowThrough app chat (still separate messages; ideal is one Slack seat per persona).
5. **Save** → **▶ Demo → Slack**
6. In Slack: open **Apps → FollowThrough** (DMs) and `#team-followthrough` (summary only)

Or put the same values in `.env` and restart.

## C. Pitch script

1. Open Slack logged in as FollowThrough (or a shared demo account)
2. In the app: **▶ Demo → Slack** (or Home → Demo English + Hindi)
3. Watch `#team-followthrough` get the task summary
4. Open DMs — each owner gets buttons
5. Click **Help me with this** → local step plan (no API required)
6. Activity tab shows the audit trail

## D. Cursor note

Cursor’s Slack channel subscriptions need a workspace linked in Cursor Settings → Slack.  
For the hackathon pitch, **webhook + bot token in the FollowThrough UI** is the reliable path and does not depend on Cursor Slack auth.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Nothing in Slack | Webhook URL / channel wrong; re-Save + Send test |
| `messages_tab_disabled` | Webhook must target a **channel**, not the app Messages tab |
| No DMs | Need real `xoxb-` + real user IDs in `members.json` (not `U_*_DEMO`) |
| Buttons open blank | Run demo on this laptop; `BASE_URL=http://127.0.0.1:8765` |
