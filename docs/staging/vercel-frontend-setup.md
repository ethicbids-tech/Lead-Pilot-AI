# Vercel Frontend Setup Guide
1. Import `https://github.com/ethicbids-tech/Lead-Pilot-AI` in Vercel with **Root Directory** = `frontend`.
2. Build settings: `npm ci` / `npm run build` (Next.js `15.5.29` auto-detected).
3. Set Environment Variables (Staging / Preview):
   - `NEXT_PUBLIC_API_URL=https://<your-render-staging-service>.onrender.com`
   - `NEXT_PUBLIC_APP_NAME=LeadPilot AI`
   - `NEXT_PUBLIC_APP_VERSION=0.5.0`
4. **Never** put backend secrets (`SECRET_KEY`, `DATABASE_URL`, `RESEND_API_KEY`, `AI_API_KEY`) in Vercel `NEXT_PUBLIC_*` vars.
5. **Commercial Restriction:** Vercel Hobby is strictly for personal/non-commercial use. **Vercel Pro approval is required** before commercial/institutional pilot or production usage.
6. **Preview Deployments:** Keep `CORS_ORIGINS` restricted to the explicit staging URL; do not use `*` wildcards.
