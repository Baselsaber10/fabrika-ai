import "server-only";

// Shared by the /api routes. The browser talks only to these routes; they hold the
// model API's key, check every request, and pass on only what the model API returns.

import { NextResponse } from "next/server";

const API_URL = (process.env.FABRIKA_API_URL || "https://fabrika-api.vercel.app").replace(/\/+$/, "");
const TIMEOUT_MS = 30_000;

export function fail(status: number, code: string) {
  return NextResponse.json({ error: code }, { status, headers: { "Cache-Control": "no-store" } });
}

/** Refuses calls made by other websites from a visitor's browser. */
export function sameOrigin(req: Request): boolean {
  const site = req.headers.get("sec-fetch-site");
  if (site && site !== "same-origin" && site !== "none") return false;
  const origin = req.headers.get("origin");
  if (!origin) return true;
  const host = req.headers.get("x-forwarded-host") || req.headers.get("host");
  try {
    return new URL(origin).host === host;
  } catch {
    return false;
  }
}

// A first, per-instance limit. Serverless instances do not share memory, so this only
// slows down one client hammering one instance; the platform firewall is the real limit.
const hits = new Map<string, number[]>();
export function limited(req: Request, perMinute: number): boolean {
  const ip = (req.headers.get("x-forwarded-for") || "").split(",")[0].trim() || "unknown";
  const now = Date.now();
  const recent = (hits.get(ip) || []).filter((t) => now - t < 60_000);
  recent.push(now);
  hits.set(ip, recent);
  if (hits.size > 5000) hits.clear();
  return recent.length > perMinute;
}

/** Calls the model API with the key. Returns the API's response, or null when it cannot be reached. */
export async function callApi(path: string, init: { method: "POST"; body: BodyInit; json?: boolean }): Promise<Response | null> {
  const key = process.env.FABRIKA_API_KEY;
  if (!key) throw new Error("FABRIKA_API_KEY is not set");
  const headers: Record<string, string> = { "X-API-Key": key };
  if (init.json) headers["Content-Type"] = "application/json";
  try {
    return await fetch(API_URL + path, {
      method: init.method,
      body: init.body,
      headers,
      cache: "no-store",
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
  } catch (e) {
    console.error(`model API ${path} unreachable:`, e instanceof Error ? e.name : "error");
    return null;
  }
}

/** Passes the API's JSON on when it worked; otherwise a short error code, never the API's own text. */
export async function relay(res: Response | null, path: string) {
  if (!res) return fail(502, "upstream_unreachable");
  if (res.ok) {
    const body = await res.json();
    return NextResponse.json(body, { headers: { "Cache-Control": "no-store" } });
  }
  console.error(`model API ${path} answered ${res.status} (ref ${res.headers.get("x-request-id") || "-"})`);
  if (res.status === 413) return fail(413, "too_large");
  if (res.status === 422) return fail(422, "invalid_input");
  if (res.status === 429) return fail(429, "busy");
  return fail(502, "upstream_error");
}
