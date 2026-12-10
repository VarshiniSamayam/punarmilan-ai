# PUNARMILAN.AI

**Lost Doesn't Mean Gone Forever.**

Built for **PromptWars × NIAT_KKH** · The Lost & Found Detective

Meet **Milo**, a lost-and-found detective that compares photos, descriptions, time, and location to find possible matches. A finder reviews the ownership claim, then a one-time code confirms the handover.

![PUNARMILAN.AI homepage with Milo and buttons for reporting lost or found items](docs/preview.png)

## How it works

**Report → Match → Verify → Reunite**

| Step | What you do |
| --- | --- |
| Report | File a lost or found item. A photo and exact timestamp are optional. |
| Match | Check **Match Radar**. The evidence board shows what matches, what conflicts, and what is missing. |
| Verify | Submit a private clue. The **Finder** reviews the claim and chooses whether to approve the handover. |
| Reunite | Meet at the agreed public spot. The finder redeems the owner's one-time **Reunion Pass**. |

**What makes it different** — Milo helps fill in the report, Visual DNA describes visible photo clues, and a memory timeline helps narrow down the last known location. Private workspaces keep cases accessible after signing out and back in. Ghost Mode shields sensitive item details. In-app notifications track the case through recovery.

## Try the campus demo

1. Click **Try campus demo → Start sample report → Use demo bottle details**.
2. File the report, then open the **library bottle match** and submit the clue shown in the guide.
3. Switch to **Finder** to approve the handover. Switch to **Owner** to generate the pass, then switch back to **Finder** to redeem it.

<details>
<summary><strong>Run locally</strong></summary>

Requires Python 3.10+ and Node.js 22+.

```powershell
npm ci
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
npm run build
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --port 8000
```

Open [localhost:8000](http://127.0.0.1:8000). Local reports use SQLite. For live Gemini on Windows, run [start-gemini.ps1](scripts/start-gemini.ps1) from PowerShell and enter your key at the masked prompt. Without Gemini, guided prompts and manual visual clues are available.

</details>

<details>
<summary><strong>Deploy and test</strong></summary>

| Target | Setup |
| --- | --- |
| Vercel + Supabase | Run [setup.sql](supabase/setup.sql) in Supabase. Import this repo in Vercel. Set `STORAGE_BACKEND=supabase`, `SUPABASE_URL`, and `SUPABASE_SECRET_KEY` in Vercel's server environment. |
| Cloud Run | Use the [Dockerfile](Dockerfile). Set `STORAGE_BACKEND=firestore` and `IMAGE_BUCKET`, then grant the service account access to Firestore and the private bucket. |
| Gemini | Configure `GEMINI_API_KEY` on the server. See [.env.example](.env.example) for the available settings. |

Run backend tests with `python -m pytest -q`. Run the Chrome workflow tests with `npm run build`, then `npx playwright install chromium` and `npm test`.

The local report-to-reunion flow is verified. Live Gemini and cloud deployments still need a credentials-backed check.

</details>
