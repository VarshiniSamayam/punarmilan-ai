# PUNARMILAN.AI

**Lost Doesn't Mean Gone Forever.**

PromptWars Ã— NIAT_KKH Â· The Lost & Found Detective

Milo turns lost and found reports into investigations. The Match Radar compares the evidence. A finder reviews a private claim, then the owner and finder complete a handover with a one-time Reunion Pass.

## What the app does

PUNARMILAN.AI is a lost-and-found workspace. The owner files a lost report, the finder files a found report, and Milo looks for leads inside their shared workspace. Users can inspect why a match appeared before sharing a private claim. After the finder approves it, both parties meet at a public location and use a one-time code to close the case.

| Feature | What it does in the app |
| --- | --- |
| Landing page and campus demo | Explains the recovery workflow and opens an isolated fictional demo with Owner and Finder roles. |
| Workspace dashboard | Shows case files, potential matches, claims awaiting review, recent notifications, and completed reunions. |
| Lost and found reports | Collects the item, category, description, location, approximate time, and visual clues. Photos and the exact timestamp are optional. Finders can record a preferred public handover location. |
| Milo chat | Asks follow-up questions and suggests report fields the user can review. With Gemini unavailable, Milo uses guided prompts. |
| Visual DNA | Extracts attributes such as color, shape, and material from a photo when Gemini is configured. Uncertain observations are flagged for review. Users can enter or correct attributes manually. |
| Memory reconstruction | Records places and activities after the item was last seen. Confirmed and uncertain stops contribute differently to location matching. |
| Smart Match Radar | Ranks potential leads by similarity and supports sorting by score and filtering by status. |
| Investigation timeline and evidence board | Shows case events, compares reports side by side, and explains shared, conflicting, and missing clues. |
| Secret Clue Vault and Ghost Mode | Stores a verification clue privately. Ghost Mode hides sensitive item details and images from the other party and applies automatically to ID holders, wallets, documents, and electronics. |
| Ownership verification | Lets the owner submit a private answer. A clue match helps the finder review the claim. The finder can approve or decline it. |
| Notifications center | Records in-app updates for matches, claims, handover decisions, and recovery. Users can mark messages as read. |
| Reunion Center | Shows approved handovers and completed cases. A finder redeems the owner's single-use Reunion Pass at handover. |
| Private workspace sign-in | Members create or join a workspace, set a password, and save their workspace login ID. Signing back in restores the same cases. |

## How a case moves from lost to recovered

```mermaid
flowchart LR
    R[File lost or found report] --> M[Match Radar ranks leads]
    M --> E[Compare the evidence]
    E --> C[Owner submits private claim]
    C --> D{Finder reviews}
    D -->|Decline| X[Claim declined]
    D -->|Approve| P[Owner generates Reunion Pass]
    P --> H[Finder redeems pass at handover]
    H --> Z[Item recovered and case closed]
```

1. **Report.** File a lost or found item. The backend validates the report and checks open opposite-type reports from other members of the same workspace.
2. **Investigate.** The match engine compares eligible reports. It stores up to eight ranked leads for a new report, updates the timeline, and notifies the participants.
3. **Inspect.** Open a match to compare each report and its evidence. Scores estimate similarity. Ownership requires human review.
4. **Verify.** The owner answers an item-specific private question. The finder reviews the answer and either declines the claim or approves a public handover.
5. **Reunite.** The owner generates a pass valid for 30 minutes. The finder enters it at handover. Successful redemption closes the case and notifies both participants. Each pass allows up to five redemption attempts and can be used once.

### How match scores work

| Signal | Default weight | Comparison |
| --- | --- | --- |
| Visual DNA | 35% | Overlap between stored visual attributes |
| Description | 25% | Word overlap and Gemini-derived keywords when both reports have them |
| Location | 15% | Place names, remembered stops, or distance when both reports include coordinates |
| Timeline | 15% | Time elapsed between the reported loss and discovery |
| Distinctive features | 10% | Overlap between shareable identifying features |

Reports with different categories or clearly incompatible timestamps are excluded. The engine recalculates the weights over the signals it can compare, so a missing image or timestamp does not automatically lower a score. The evidence board explains which signals were available and where they agreed or conflicted.

## Architecture and storage

The React, TypeScript, and Vite frontend calls FastAPI on the same origin. FastAPI handles sign-in, access control, reports, matching, claim review, and pass redemption. The Coordinator records events from those operations. The Vision and Detective modules call Gemini when configured. Matching, verification, and handover state transitions run in the application backend.

| Mode | Workspace data | Photos |
| --- | --- | --- |
| Local | SQLite | Local sanitized JPEGs |
| Vercel demo | Supabase Postgres | Private Supabase Storage bucket |
| Cloud Run | Google Cloud Firestore | Private Google Cloud Storage bucket |

The app controls access to cases and photos on the server. Session cookies are HTTP-only, sign-out revokes the current token, and passwords, private clue answers, and redemption codes use salted scrypt hashes. The upload pipeline accepts JPEG, PNG, and WebP up to 4 MiB, then re-encodes accepted files as JPEG to strip unnecessary metadata. Service keys are read from server-side settings.

## Try the demo

Open **Try campus demo** on the homepage. The on-screen guide tells you when to file the fictional blue bottle, open its match, submit the sample clue, switch to Finder, approve a handover, and redeem a pass. A private workspace uses separate logins and a single-use invitation for each additional participant.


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

Open [the local app](http://127.0.0.1:8000). SQLite and sanitized JPEGs persist under the ignored data directory. Use **Try campus demo** for fictional data and role switching. For actual reports, use **Private workspace** and send a one-use invitation to another participant. Use **Set up sign-in** on the dashboard, choose a password, and save the workspace login ID. Each invited member sets up their own sign-in. **Sign out** revokes the browser session. Use **Sign in** to return to the same cases, even from another browser. There is no email login or password reset.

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
| GEMINI_MODEL | Gemini model ID. Defaults to gemini-3.8-flash. |
| STORAGE_BACKEND | `sqlite` locally, `supabase` on Vercel, or `firestore` on Cloud Run. |
| SQLITE_PATH | Local SQLite file. Defaults to data/cases.db. |
| IMAGE_PATH | Local image directory. Defaults to data/images. |
| IMAGE_BUCKET | Private Cloud Storage bucket. Required on Cloud Run. |
| SUPABASE_URL | HTTPS URL of the Supabase project. |
| SUPABASE_SECRET_KEY | Server-side Supabase secret. |
| SUPABASE_IMAGE_BUCKET | Private bucket name. Defaults to `punarmilan-images`. |
| APP_ORIGIN | Optional explicit origin for same-service deployments behind a proxy. |
| MATCH_*_WEIGHT | Optional overrides for VISUAL_DNA, DESCRIPTION, LOCATION, TIMELINE and DISTINCTIVE_FEATURES. |

Gemini handles image observations, report keywords and Milo conversations. Match scores combine available signals and exclude incompatible categories and clearly conflicting times. Location uses campus labels, memory stops and optional approximate map coordinates. Protected categories suppress details and images in counterpart views. The finder sees a submitted claim during review and decides whether to approve it. Stored private clues and passes use salted scrypt hashes.

Create a key in [Google AI Studio](https://aistudio.google.com/api-keys). On Windows, start the app with Gemini enabled using the masked prompt:

```powershell
.\scripts\start-gemini.ps1
```

The script checks Milo and Gemini image analysis with fictional inputs, then serves the app at http://127.0.0.1:8011. The app still starts if the checks fail and falls back to guided prompts and manual photo clues when Gemini is unavailable. Pass `-CheckOnly` to verify the key without starting the server. If the check fails, use its specific DNS, timeout or HTTP status message. If the model is unavailable to your project, use `-Model MODEL_ID` with an available text-and-image Gemini model from AI Studio. The key stays in the process environment and is cleared when the script exits if entered at the prompt. For free-tier testing, use fictional photos and reports because Google may use free-tier requests to improve its products. See [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing). Upload a fictional, non-sensitive item photo and check for reviewed observations labelled Gemini. Ask Milo a multi-turn question and check for the Gemini label. Try the same flow without the key and confirm the manual fallback. API tests mock Vision and run without cloud credentials.

## Deploy one Cloud Run service

Use a Google Cloud project with approved billing and enabled Cloud Run, Cloud Build, Artifact Registry, Firestore, Cloud Storage and Secret Manager APIs. Provision the default Firestore database in Native mode and a private bucket with public access prevention. Give the runtime service account Firestore User access and bucket-scoped Storage Object User access. If using Gemini, create a Secret Manager secret called gemini-api-key and give the runtime identity Secret Accessor on that secret. Use service identity credentials. Avoid downloading service account keys.

Configure the source deployer and Cloud Build permissions per [Cloud Run source deployment](https://docs.cloud.google.com/run/docs/deploying-source-code). Deploy from the project directory once external publishing is authorized:

```powershell
gcloud run deploy punarmilan-ai --source . --project PROJECT_ID --region REGION --service-account RUNTIME_SERVICE_ACCOUNT --allow-unauthenticated --set-env-vars STORAGE_BACKEND=firestore,IMAGE_BUCKET=BUCKET_NAME --set-secrets GEMINI_API_KEY=gemini-api-key:1 --max-instances 2
```

Omit the secret flag when demonstrating manual mode. Visit the URL returned by Cloud Run, check /api/health, and repeat the full demo from a clean browser session. Verify a second session cannot open the first session's case or photo. Keep the service available through the competition results.

The production image listens on PORT and serves the built frontend and API together. Production requires Firestore and Cloud Storage so a container restart does not discard user reports. The Firestore adapter keeps a transactionally updated document per workspace. Suitable for small campus evaluations, it needs record-level storage and retention policies before large-scale use.

## GitHub and submission

The public source is available at [VarshiniSamayam/punarmilan-ai.git](https://github.com/VarshiniSamayam/punarmilan-ai.git).

Review `git status --short` and `git add --dry-run .` before committing. Create a public repository without generated files, commit on main, and publish only main. Check `git ls-remote --heads origin` for exactly one branch and `git count-objects -vH` after packing to verify the history size. Also check the GitHub repository size before submitting. Submit the HTTPS clone URL ending in .git.

The submission requires the public GitHub clone URL, public Cloud Run URL and public LinkedIn post URL. Open all three in a signed-out browser before submitting manually. The competition allows two submissions and counts the latest score.

## 90-second judge walkthrough

- **0â€“15s** Open Try campus demo and explain that Milo investigates reports as soon as they are filed.
- **15â€“30s** Start sample report, use the bottle details, continue through the form and file it. Point to the timeline entry for the candidate scan.
- **30â€“50s** Open the library bottle match. Show shared clues and missing evidence. Explain that the percentage is a similarity estimate.
- **50â€“70s** Submit the demo ownership detail shown in the guide. Switch to Finder and approve at the public meeting location.
- **70â€“90s** Switch to Owner, generate and copy the pass, then switch to Finder and confirm the reunion. Open Notifications to show the recovery event.

## Current status and limits

The local workflow has been tested end to end. The automated suite mocks external Gemini and Supabase calls. Live Gemini, hosted Supabase, Vercel, and Cloud Run still need to be verified with configured credentials. The app currently uses in-app notifications and workspace-specific login IDs. Password reset, email notifications, SMS, and live maps are outside the current prototype.

## LinkedIn post draft

Lost doesnâ€™t mean gone forever. I built **PUNARMILAN.AI** for PromptWars Ã— NIAT_KKHâ€™s Lost & Found Detective challenge.

Milo compares reports using visual attributes, descriptions, time and location. The evidence board shows why a match surfaced. A finder reviews a private ownership claim before approving a handover, and a one-time Reunion Pass closes the case.

Try the fictional campus demo to follow a lost bottle all the way back to its owner.

Demo [Cloud Run URL]

Code [public GitHub clone URL]

#PromptWars #LostAndFound #Gemini #GoogleCloud

## Public demo on Vercel with Supabase

Use a personal Vercel project and a Supabase project for the public demo.

1. In the Supabase SQL Editor, run [setup.sql](supabase/setup.sql). It creates a workspace table with RLS and a private JPEG bucket. The FastAPI backend continues to manage workspace login, authorization and handover.
2. Import the repository in Vercel using the FastAPI framework preset. The repository includes the frontend build command. Set the following **server-side** environment variables in the Vercel dashboard.

| Variable | Value |
| --- | --- |
| STORAGE_BACKEND | supabase |
| SUPABASE_URL | The HTTPS project URL from Supabase |
| SUPABASE_SECRET_KEY | A backend secret key from Supabase |
| SUPABASE_IMAGE_BUCKET | punarmilan-images |
| GEMINI_API_KEY | The Google AI Studio key, optional for fallback mode |

3. Deploy, open the public URL, and choose **Try campus demo**. Confirm that Milo chat, photo upload, and the complete claim-to-reunion flow work. Test a new workspace from another browser and confirm that photos are limited to authorized participants.

The Vercel link is for the public demo. The competition instructions list a Cloud Run URL as a separate submission requirement.
