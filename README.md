# Digital Twin — Photo → 3D Avatar + Garment Try-On

Full plan/context: see `.claude/plans/joyful-stargazing-squid.md` in this user's Claude Code plans folder (or ask the assistant to recap it).

Status: **Phase 0 complete** (scaffold + infra proof). Phase 1 (photo → avatar pipeline) in progress.

## Stack

- `apps/mobile` — Expo + React Native (TypeScript), SDK 54, `expo-router`, 3D viewer via `@react-three/fiber/native` + `expo-gl`.
- `apps/api` — FastAPI backend. SQLite for now (`data/db/app.sqlite3`), local filesystem storage (`data/storage/`). No Docker required yet.
- `workers/ml_worker` — in-process worker that polls the `jobs` table and dispatches to handlers in `tasks/`. Stands in for RQ+Redis until Docker is set up.
- `packages/ml` — shared ML code (used by the worker), built out in Phase 1/2.
- `infra/docker-compose.yml` — target Phase 3 infra (Postgres/Redis/MinIO). **Not in use yet** — Docker Desktop isn't installed on this machine.

## Prerequisites

- Python 3.11 (via `py -3.11`, already present on this machine).
- Node.js/npm (already present).
- A phone with **Expo Go** installed, matching the project's Expo SDK — see the SDK version note below, this bit us once already.

## Running everything locally

**1. Backend API** (from `apps/api`, using the repo-root `.venv`):
```
../../.venv/Scripts/python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000
```
`--host 0.0.0.0` is required — binding to the default `127.0.0.1` means your phone can't reach it over the network, only the laptop itself can.

**2. ML worker** (from `workers/ml_worker`):
```
../../.venv/Scripts/python.exe worker.py
```

**3. Mobile app** (from `apps/mobile`):
```
EXPO_PUBLIC_API_URL="http://<your-laptop-LAN-IP>:8000" npx expo start
```
Find your LAN IP with `ipconfig` (Windows) — use whichever adapter's IP is on the same network as your phone. Scan the printed QR with Expo Go.

If you don't have an Android emulator/Xcode set up (this machine doesn't), testing via Expo Go on a physical phone over the same network is the primary dev loop.

## Gotcha: Expo SDK version must match your installed Expo Go app

Expo Go only supports one (or a couple of adjacent) SDK version(s) at a time, and app store rollouts lag behind npm releases. `create-expo-app@latest` grabs the newest SDK on npm, which can be newer than what's installed on your phone ("project is incompatible with this version of Expo Go").

Check your Expo Go app's supported SDK version, then match the project to it:
```
cd apps/mobile
npm install expo@~<major>.0.0   # e.g. ~54.0.0
npx expo install --fix          # aligns all expo-* packages + react-native to that SDK
```
After changing SDK versions, also check `app.json`'s `plugins` array — a config plugin valid for one SDK's version of a package (e.g. `expo-status-bar`) can fail to resolve after downgrading, since older package versions may not ship a config plugin at all. Remove it from `plugins` if `expo install --fix` warns about it.

Currently pinned to **SDK 54** (matches the phones used for testing: iPhone Expo Go and Android Expo Go, both SDK 54).

## Known limitations (by design, not bugs)

- No cloud GPU — this whole pipeline is CPU-only, chosen to fit this laptop's hardware (see plan for details).
- MakeHuman (not SMPL/SMPL-X) is the body model, specifically to avoid SMPL's non-commercial license.
- Garment draping uses classical thin-plate-spline warping onto a fixed avatar texture, not cloth simulation — expect a "warped decal" look, not photorealism.
- Back/side of the avatar and garments are approximated from the single front photo — this is a fundamental limit of single-image capture, not something to try to fix.
