# Telegram Video Downloader Bot (বাংলা)

## ফিচার
- yt-dlp সমর্থিত বহু সাইটের লিংক গ্রহণ
- 360p, 720p, সর্বোচ্চ কোয়ালিটি ও অডিও নির্বাচন
- বাংলা নির্দেশনা
- Admin-only `/stats` কমান্ড
- Telegram polling bot; একই সময়ে একাধিক request প্রসেস করার জন্য async handler

## গুরুত্বপূর্ণ সীমাবদ্ধতা
- yt-dlp সমর্থিত সাইটের তালিকা: https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md
- সব সাইট/ভিডিও সবসময় কাজ করবে না। ব্যক্তিগত, লগইন-সুরক্ষিত, DRM বা সাইটের নিষেধাজ্ঞা পাশ কাটানো ভিডিও ডাউনলোড করে না।
- YouTube/TikTok/Meta-এর নিয়ম, কপিরাইট ও স্থানীয় আইন মেনে ব্যবহার করুন।
- Telegram Bot API-তে বটের আপলোড সীমা/হোস্টের মেমোরি ও CPU সীমা প্রভাব ফেলতে পারে। `MAX_UPLOAD_MB` কমিয়ে রাখুন।
- Render-এর free worker/hosting availability ও sleep policy পরিবর্তন হতে পারে; দীর্ঘমেয়াদি নিরবচ্ছিন্ন বটের জন্য paid always-on server লাগতে পারে।
- এই starter bot-এর `/stats` শুধু চলমান process-এর memory-তে হিসাব রাখে; restart হলে reset হয়। স্থায়ী user database, rate limit, queue, moderation এবং abuse prevention production-এর আগে যোগ করা উচিত।

## ১) Telegram Bot তৈরি
1. Telegram-এ `@BotFather` খুলুন।
2. `/newbot` লিখুন, বটের display name দিন।
3. username দিন, শেষে `bot` থাকতে হবে।
4. BotFather-এর token গোপন রাখুন; কারও কাছে পাঠাবেন না।

## ২) Admin ID বের করুন
Telegram-এ `@userinfobot` ব্যবহার করে নিজের numeric ID জেনে নিন। এরপর Render-এর `ADMIN_IDS` environment variable-এ ID বসান। একাধিক admin হলে comma-separated: `12345678,98765432`.

## ৩) GitHub-এ কোড দিন
1. GitHub account খুলুন।
2. New repository তৈরি করুন (যেমন `telegram-video-downloader`)।
3. এই ZIP-এর `bot.py`, `requirements.txt`, `render.yaml` ফাইল আপলোড করুন।

## ৪) Render-এ deploy
1. https://render.com এ account খুলুন এবং GitHub connect করুন।
2. New → Blueprint (বা YAML deploy) থেকে repository নির্বাচন করুন; `render.yaml` পড়ে service তৈরি হবে।
3. Service-এর Environment-এ `BOT_TOKEN` যোগ করুন এবং `ADMIN_IDS`-এ আপনার ID দিন।
4. Deploy/Build শেষ হওয়া পর্যন্ত অপেক্ষা করুন; Logs-এ `python bot.py` চলতে দেখা উচিত।
5. Telegram-এ বটের username খুলে `/start` পাঠিয়ে পরীক্ষা করুন।

**ফ্রি প্ল্যান সতর্কতা:** Render-এর free availability এবং worker support সময়ে সময়ে বদলায়। ফ্রি worker না থাকলে polling bot-কে free web service-এ চালানো নির্ভরযোগ্য নয়; server sleep হলে বটও থেমে যেতে পারে। Render-এর বর্তমান pricing/docs দেখে deploy করুন।

## ৫) লোকাল কম্পিউটারে চালানো
Python 3.11 বা নতুন ইনস্টল করুন। এই ফোল্ডারে terminal খুলে:
```bash
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
# Windows PowerShell:
$env:BOT_TOKEN="YOUR_TOKEN"
$env:ADMIN_IDS="YOUR_TELEGRAM_NUMERIC_ID"
python bot.py
```
লোকাল চালালে কম্পিউটার/ইন্টারনেট বন্ধ হলে বট বন্ধ হবে।

## ৬) বটের নাম ও লোগো
BotFather → `/mybots` → আপনার বট → Edit Bot → Edit Botpic থেকে square logo upload করুন। Display name/description-ও সেখানে বদলাতে পারবেন।

## নিরাপত্তা
- Token কখনো GitHub-এ বা public chat-এ রাখবেন না।
- Token প্রকাশ পেলে BotFather-এ `/revoke` করে নতুন token নিন।
- Public launch-এর আগে per-user rate limit, persistent database, download queue, disk cleanup, logging, error handling ও abuse controls যোগ করুন।
