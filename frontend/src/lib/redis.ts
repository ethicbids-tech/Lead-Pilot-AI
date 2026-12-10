import { Redis } from "@upstash/redis";

/**
 * Server-side Upstash Redis REST client.
 * Reads UPSTASH_REDIS_REST_URL and UPSTASH_REDIS_REST_TOKEN from process.env.
 * Do NOT import this module in Client Components or expose credentials via NEXT_PUBLIC_*.
 */
export const redis = Redis.fromEnv();
