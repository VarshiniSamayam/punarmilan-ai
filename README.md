# PUNARMILAN.AI

**Lost Doesn't Mean Gone Forever.**

PromptWars Ã— NIAT_KKH Â· The Lost & Found Detective

Milo turns lost and found reports into investigations. The Match Radar compares the evidence. A finder reviews a private claim, then the owner and finder complete a handover with a one-time Reunion Pass.

## Run locally

From the project directory with Python 3.10+ and Node 22+ installed:

```powershell
npm ci
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-test.txt
npm run build
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

Open [the local app](http://127.0.0.1:8000). SQLite and sanitized JPEGs persist under the ignored data directory. Use **Try campus demo** for fictional data and role switching. For actual reports, use **Private workspace** and send a one-use invitation to another participant. Keep the browser session cookie to retain access. There is no email login or account recovery.

For hot reload, start the API and run `npm run dev` in a second terminal. Vite proxies API requests to port 8000.

## Verify

```powershell
python -m pytest -q
npm run build
npx playwright install chromium
npm test
```

Set `PW_CHANNEL=chrome` or `msedge` in the shell to use an existing local browser. Browser tests run the built application against a separate local server.

## Google services and settings

The app reads environment variables from the process. The [example settings](.env.example) describe the expected names. Export the settings before launching, or provide them through your platform's secret and environment configuration.

| Setting | Purpose |
| --- | --- |
| GEMINI_API_KEY | Optional server-side Gemini API key. Without it, image analysis is unavailable and Milo uses guided prompts. |
| GEMINI_MODEL | Gemini model ID. Defaults to gemini-2.5-flash. |
| STORAGE_BACKEND | sqlite for local development or firestore for Cloud Run. |
| SQLITE_PATH | Local SQLite file. Defaults to data/cases.db. |
| IMAGE_PATH | Local image directory. Defaults to data/images. |
| IMAGE_BUCKET | Private Cloud Storage bucket. Required on Cloud Run. |
| APP_ORIGIN | Optional explicit origin for same-service deployments behind a proxy. |
| MATCH_*_WEIGHT | Optional overrides for VISUAL_DNA, DESCRIPTION, LOCATION, TIMELINE and DISTINCTIVE_FEATURES. |

Gemini handles image observations, report keywords and Milo conversations. Match scores combine available signals and exclude incompatible categories and clearly conflicting times. Location uses campus labels, memory stops and optional approximate map coordinates. Protected categories suppress details and images in counterpart views. The finder sees a submitted claim during review and decides whether to approve it. Stored private clues and passes use salted scrypt hashes.

To verify a live Gemini key, start the app with the key exported. Upload a fictional, non-sensitive item photo and check for reviewed observations labelled Gemini. Ask Milo a multi-turn question and check for the Gemini label. Try the same flow without the key and confirm the manual fallback. API tests mock Vision and run without cloud credentials.

## Deploy one Cloud Run service

Use a Google Cloud project with approved billing and enabled Cloud Run, Cloud Build, Artifact Registry, Firestore, Cloud Storage and Secret Manager APIs. Provision the default Firestore database in Native mode and a private bucket with public access prevention. Give the runtime service account Firestore User access and bucket-scoped Storage Object User access. If using Gemini, create a Secret Manager secret called gemini-api-key and give the runtime identity Secret Accessor on that secret. Use service identity credentials. Avoid downloading service account keys.

Configure the source deployer and Cloud Build permissions per [Cloud Run source deployment](https://docs.cloud.google.com/run/docs/deploying-source-code). Deploy from the project directory once external publishing is authorized:

```powershell
gcloud run deploy punarmilan-ai --source . --project PROJECT_ID --region REGION --service-account RUNTIME_SERVICE_ACCOUNT --allow-unauthenticated --set-env-vars STORAGE_BACKEND=firestore,IMAGE_BUCKET=BUCKET_NAME --set-secrets GEMINI_API_KEY=gemini-api-key:1 --max-instances 2
```

Omit the secret flag when demonstrating manual mode. Visit the URL returned by Cloud Run, check /api/health, and repeat the full demo from a clean browser session. Verify a second session cannot open the first session's case or photo. Keep the service available through the competition results.

The production image listens on PORT and serves the built frontend and API together. Production requires Firestore and Cloud Storage so a container restart does not discard user reports. The Firestore adapter keeps a transactionally updated document per workspace. Suitable for small campus evaluations, it needs record-level storage and retention policies before large-scale use.

## Publish to GitHub

Review `git status --short` and `git add --dry-run .` before committing. Create a public repository without generated files, commit on main, and publish only main. Check `git ls-remote --heads origin` for exactly one branch and `git count-objects -vH` after packing to verify the history size. Also check the GitHub repository size before submitting. Submit the HTTPS clone URL ending in .git.

The submission requires the public GitHub clone URL, public Cloud Run URL and public LinkedIn post URL. Open all three in a signed-out browser before submitting manually. The competition allows two submissions and counts the latest score.

## 90-second judge walkthrough

- **0â€“15s** Open Try campus demo and explain that Milo investigates reports as soon as they are filed.
- **15â€“30s** Start sample report, use the bottle details, continue through the form and file it. Point to the timeline entry for the candidate scan.
- **30â€“50s** Open the library bottle match. Show shared clues and missing evidence. Explain that the percentage is a similarity estimate.
- **50â€“70s** Submit the demo ownership detail shown in the guide. Switch to Finder and approve at the public meeting location.
- **70â€“90s** Switch to Owner, generate and copy the pass, then switch to Finder and confirm the reunion. Open Notifications to show the recovery event.

## LinkedIn post draft

Lost doesnâ€™t mean gone forever. I built **PUNARMILAN.AI** for PromptWars Ã— NIAT_KKHâ€™s Lost & Found Detective challenge.

Milo compares reports using visual attributes, descriptions, time and location. The evidence board shows why a match surfaced. A finder reviews a private ownership claim before approving a handover, and a one-time Reunion Pass closes the case.

Try the fictional campus demo to follow a lost bottle all the way back to its owner.

Demo [Cloud Run URL]

Code [public GitHub clone URL]

#PromptWars #LostAndFound #Gemini #GoogleCloud
