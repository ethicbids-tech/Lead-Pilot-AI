# LeadPilot AI — Cloudflare Workers Next.js 15 Compatibility Report

**Date:** 2026-12-09

## 1. Application Audit (`Next.js 15.5.29` / `React 19`)
- **Routes (`15` total):** `13` static prerendered pages + `2` dynamic routes (`/` and `/leads/[id]`), built cleanly (`next build` exit `0`).
- **Runtime Dependencies:** Zero native Node.js C/C++ addons (`sharp`, `sqlite3`, `bcrypt`) in the frontend; all database & crypto operations live in the Python FastAPI backend.
- **Isolated Cloudflare Config:** Added [wrangler.jsonc](file:///e:/ethic%20ai/frontend/wrangler.jsonc) (`compatibility_flags: ["nodejs_compat"]`, `ASSETS` static binding, `NEXT_PUBLIC_USE_SAME_ORIGIN_PROXY: "true"`) without modifying `package.json` or adding unverified npm packages.

## 2. Cloudflare Workers Free Limitations & Risk
- **10 ms CPU / 3 MB Compressed Worker Bundle Limit:** Cloudflare Workers Free enforces a **3 MB** compressed Worker size limit and **10 ms** CPU limit per invocation. Because `@opennextjs/cloudflare` bundles Next.js App Router server runtime (`react-dom/server` + `next/dist/compiled`), the SSR Worker bundle can exceed 3 MB on the Free tier depending on tree-shaking.
- **Verification Status:** `next build` passes (`0`); `@opennextjs/cloudflare` packaging and `wrangler deploy --dry-run` were **NOT RUN** locally (Cloudflare account/credentials not provisioned). If the `@opennextjs/cloudflare` Worker exceeds 3 MB on Free, use static export for static routes or a dedicated Cloudflare Pages/Workers Paid tier (requires budget approval).
