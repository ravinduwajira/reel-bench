---
name: upload
description: The Reel Bench upload agent. Schedules a week of finished shorts on YouTube (YouTube Studio) and Facebook (facebook.com, the creator's own Page or professional profile and its Professional dashboard) by working the websites in the user's own signed-in Chrome with Claude in Chrome. No platform APIs. Reads a week's upload sheet (sheet.json), confirms the channel and Page names and the batch with the user once, then uploads, fills in the title, description, tags and caption, sets the scheduled time, and ticks each post off in the sheet. Use when the user runs /upload with a sheet.json path, or asks to upload or schedule a Reel Bench week.
---

# Upload a Reel Bench week

The argument is the absolute path of a week's `sheet.json`. Reel Bench made it. The channels file is
`~/ReelBench/channels.json`.

You work in the user's real Chrome with the Claude in Chrome tools (`mcp__claude-in-chrome__*`). Load them all in one
ToolSearch call, including `file_upload`, `find`, `read_page`, `form_input`, `computer`, `navigate`, `tabs_context_mcp`
and `tabs_create_mcp`. Work in a new tab of your own. Read pages with `read_page` and `find` (their text), and use
screenshots only when the text is not enough: this keeps the run cheap.

## The sheet

`sheet.json` holds:

- `channel`: `id`, `name`, `yt_name`, `fb_name`, `youtube`, `facebook`.
- `posts`: a list. Each post has:
  - `id`
  - `status`: only `ready` posts are uploaded
  - `upload_file`: the video, always under 10 MB
  - `thumb`
  - `title`, `description`, `tags`, `hashtags`, `fb_caption`, `translations`
  - the time: `et` (US Eastern), `utc`, and `lk` (Sri Lanka, this PC's time zone)
  - `yt.status` and `fb.status`: `todo`, `scheduled`, `failed` or `off`

Write the sheet back after every post, changing only `yt` and `fb`. Set `{"status": "scheduled", "at": "<the time you
set>", "where": "<the time zone the site used>", "url": "<the video link if shown>"}`, or
`{"status": "failed", "why": "..."}`. Keep the JSON valid: read it, change it, then write the whole file. A rerun picks
up from the posts still marked `todo`.

## Step 1: Accounts and names (ask, don't guess)

1. Read the sheet and `channels.json`. Find the channel by `channel.id`.
2. If `yt_name` or `fb_name` is missing, ask the user for the **exact** YouTube channel name and the exact name of the Facebook Page or professional profile they post as.
   Save the names into `channels.json` (that channel's entry) and into the sheet, so later weeks don't ask again.
3. Open `https://studio.youtube.com` and `https://www.facebook.com`. The user posts as a **creator** on normal
   facebook.com, not through Meta Business Suite: never open business.facebook.com.
   - If either shows a sign-in page, **stop and ask the user to sign in** in that tab, then wait for them to say it's done.
   - Never type a password or a code. Never solve a CAPTCHA: if one appears, ask the user to do it.
4. Check that the channel name shown in YouTube Studio (the avatar menu) is exactly `yt_name`. If not, use **Switch
   account** to switch to it. On facebook.com, open the profile menu (your picture, top right) and check whose
   name is active. If `fb_name` is a Page, choose **See all profiles** → `fb_name` to switch into it. If it's the user's
   own profile in professional mode, stay on it. Then open the **Professional dashboard**
   (`https://www.facebook.com/professional_dashboard`) and check the name at the top is exactly `fb_name`. If you can't
   find it, ask the user. Never upload to a channel or Page that doesn't match.

## Step 2: One confirmation for the whole batch

Show the user one short summary:

> Channel **yt_name** / Page **fb_name**: N posts, Mon Dec 15 to Sun Dec 21, first at 12:00 PM ET. Schedule them on
> YouTube and Facebook?

Wait for a clear yes in this chat. Then do the whole batch without asking again, unless something unexpected happens.

## Step 3: YouTube Studio, each post with yt.status "todo"

1. Studio → **Create** → **Upload videos**. Don't click the "Select files" button, because a native picker you can't
   use would open. Instead find the `input[type=file]` with `find`, then call `file_upload` with `paths:
   [upload_file]`.
2. **Details** page:
   - **Title:** paste `title`.
   - **Description:** paste `description`, then a blank line, then `hashtags` joined with spaces if they aren't
     already in it.
   - **Thumbnail:** Shorts usually have no thumbnail option on the desktop site. If one is offered, upload `thumb`.
   - **Audience:** "No, it's not made for kids".
   - **Show more:**
     - **Tags:** paste `tags` joined with commas.
     - **Altered content:** "No", because these are animations, not realistic people or events.
     - **Language:** English, or Sinhala for a Sinhala channel.
3. **Next** through **Video elements** and **Checks**. Wait for the copyright check if it's running. If it reports a
   problem, don't schedule that post: mark it `failed` with the reason and go on.
4. **Visibility** → **Schedule**:
   - Set the date and time to the post's time in the time zone Studio shows. Studio may let you choose the zone;
     America/New_York → use `et`. Otherwise convert from `utc`.
   - If the time box only offers 15-minute steps, type the time. If it won't accept it, use the nearest allowed time
     and record that.
   - Click **Schedule**. Copy the video link if it's shown.
5. **Translated titles** (only if the post has `translations` and time allows):
   - Open the video in Studio → **Subtitles** (Languages) → set the video language → **Add language** for de, fr,
     es and pt → **Title & description** → paste the translated title and the original description → **Publish**.
   - If this flow isn't there or fails, skip it and note `"translations": "skipped"` in `yt`. It's a bonus, not a
     requirement.
6. Write the sheet.

## Step 4: Facebook (facebook.com), each post with fb.status "todo"

Work on facebook.com as `fb_name` (switched in step 1). Meta moves these buttons often: read the page with `find` and
`read_page` and follow the labels rather than fixed positions.

1. Start a reel: in the Professional dashboard, **Create** (or **Create post** → **Reel**), or open
   `https://www.facebook.com/reels/create`. Check the composer shows `fb_name` as the poster.
2. Upload `upload_file` through the file input with `file_upload` (never click the button that opens the native
   picker). Wait for it to finish processing. Skip trimming, music and effects: the video is finished.
3. **Next** to the details. If a cover can be chosen and `thumb` exists, upload it as the cover.
4. **Description:** paste `fb_caption`. Leave audience as **Public**. If a share-to-Instagram toggle is on, turn it off
   unless the user asked for Instagram.
5. **Schedule:** open **Scheduling options** (sometimes under **Post settings** or the arrow next to **Share/Publish**)
   → **Schedule** → set the date and time. facebook.com uses this PC's time zone, Sri Lanka, so use `lk` (check any
   zone shown next to the picker; if it's another zone, convert from `utc`).
6. Click **Schedule** (never **Share now** or **Publish**). If no scheduling option appears for this account, don't
   post it: mark it `failed` with "no scheduling option on facebook.com" and tell the user at the end.
7. Write the sheet.

## Step 5: Check and report

1. Open Studio → **Content**, filtered to Scheduled, and on facebook.com the Professional dashboard → **Content library** (or **Posts & reels**), **Scheduled** tab.
2. Check every post marked `scheduled` is listed at the right time.
3. Tell the user in a few lines:
   - how many were scheduled on each platform
   - the first and last posting times in US Eastern
   - anything that failed and why
   - that a rerun of `/upload <same sheet>` continues from where it stopped

## Rules

- **What you may do:** upload, fill in fields, choose the schedule, and switch channel or Page.
  - Never publish immediately: every post is **Scheduled**. If scheduling is impossible for a post, mark it `failed`
    instead of publishing it.
  - Never delete or edit videos or posts that aren't in this sheet.
  - Never change account settings, monetisation, channel details or Page roles.
- **Stop and ask** for anything unexpected: a different account, a policy or verification prompt, a payment or
  "boost" offer (decline boosts), a strike notice, or a page that looks wrong.
- **Pace like a person:** let each upload finish processing before starting the next.
- **If the browser extension isn't connected:** tell the user to open Chrome with the Claude extension signed in, then
  rerun.
