# Firebase Dashboard (Realtime Database + Hosting)

## 0) Overview
- **STM32 (BLE)** sends telemetry.
- **Python gateway (`BLE_firebase.py`)** bridges BLE ↔ Firebase Realtime Database:
  - Writes telemetry to `RTDB /telemetry`
  - Reads control from `RTDB /control` and sends commands back to BLE
- **Web dashboard (Firebase Hosting)**:
  - Reads `RTDB /telemetry` in realtime
  - Writes `RTDB /control` (`threshold`, `buzzer_manual`)

---

## 1) Firebase Console setup
1. Create/select Firebase project (e.g., `ble-stm32`)
2. Enable **Realtime Database**  
   `Build → Realtime Database → Create Database`
3. Create a **Web App**  
   `Project settings → General → Your apps → Add app → Web`
4. (For Python) Create **Service Account Key**
   - `Project settings → Service accounts → Generate new private key`
   - Save as `serviceAccountKey.json` next to `BLE_firebase.py`

### Realtime Database Rules (quick demo)
`Realtime Database → Rules`:
```json
{
  "rules": {
    "telemetry": { ".read": true, ".write": true },
    "control":   { ".read": true, ".write": true }
  }
}
```
> After testing, tighten security (e.g. disable telemetry writes from web, add Auth).

---

## 2) Run BLE → Firebase gateway (Python)
Install dependencies:
```bash
pip install bleak firebase-admin
```

Place credentials:
- `serviceAccountKey.json` in the same folder as `BLE_firebase.py`

Run:
```bash
python BLE_firebase.py
```

Expected RTDB paths:
- `/telemetry`: `mq6_raw`, `thr`, `alarm`, `buz`, `ts`, `raw_line`
- `/control`: `threshold`, `buzzer_manual`

---

## 3) Create and deploy Web Dashboard (Firebase Hosting)

### Install Firebase CLI (requires Node.js + npm)
```bash
npm i -g firebase-tools
firebase login
```

### Initialize Hosting in a web folder
```bash
mkdir -p web-dashboard/public
cd web-dashboard
firebase init hosting
```

Recommended options:
- Use existing project: `ble-stm32`
- Public directory: `public`
- Configure as SPA: `No`
- GitHub deploy: `No`

### Add dashboard UI
Put your dashboard file here:
- `web-dashboard/public/index.html`

### Deploy
```bash
firebase deploy --only hosting
```

Open the Hosting URL shown by the CLI (e.g. `https://<project-id>.web.app`).

---

## 4) Notes / Troubleshooting
- **Dashboard still shows old UI**
  - Ensure you edited `web-dashboard/public/index.html`
  - Deploy from the `web-dashboard` folder
  - Hard refresh (Cmd+Shift+R) or try Incognito
- **Browser console shows `Permission denied`**
  - Check Realtime Database Rules
- **Dashboard loads but values don’t update**
  - Python gateway is not running or BLE is disconnected
