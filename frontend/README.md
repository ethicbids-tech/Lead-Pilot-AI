# LeadPilot AI — Frontend

Next.js 15 (`15.5.29`), React 19, TypeScript, and Tailwind CSS frontend for LeadPilot AI.

## 1. Prerequisites
- Node.js `20+` and `npm`
- Running LeadPilot AI backend (default `http://localhost:8000`)

## 2. Install Dependencies
```bash
cd frontend
npm ci
```

## 3. Environment Configuration
```bash
cp .env.example .env.local
```
Verify `NEXT_PUBLIC_API_URL=http://localhost:8000` (no trailing slash).

## 4. Run Local Development Server
```bash
npm run dev
```
Open `http://localhost:3000`.

## 5. Quality, Tests & Production Build
```bash
npm run type-check
npm test
npm run lint
npm run build
npm audit --omit=dev
```

## 6. Troubleshooting
- **API calls failing with Network Error:** Confirm backend is running on `http://localhost:8000` and `CORS_ORIGINS` in `backend/.env` includes `http://localhost:3000`.
- **Auth cookies on `http://localhost`:** `src/lib/auth.ts` sets `secure: true` only when `window.location.protocol === 'https:'`, so local HTTP development works automatically.
