// POST /api/analyze: one photo in, the damages the model found out.

import { callApi, fail, limited, relay, sameOrigin } from "@/lib/server/proxy";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

// The browser shrinks photos to about 400 KB; the hosting refuses bodies above 4.5 MB.
const MAX_BYTES = 4 * 1024 * 1024;

function looksLikeImage(b: Uint8Array): boolean {
  const jpeg = b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff;
  const png = b[0] === 0x89 && b[1] === 0x50 && b[2] === 0x4e && b[3] === 0x47;
  const webp = String.fromCharCode(...b.slice(0, 4)) === "RIFF" && String.fromCharCode(...b.slice(8, 12)) === "WEBP";
  return jpeg || png || webp;
}

export async function POST(req: Request) {
  if (!sameOrigin(req)) return fail(403, "forbidden");
  if (limited(req, 12)) return fail(429, "busy");
  const size = Number(req.headers.get("content-length") || 0);
  if (size > MAX_BYTES) return fail(413, "too_large");
  if (!(req.headers.get("content-type") || "").startsWith("multipart/form-data")) return fail(415, "unsupported");

  let image: File | null = null;
  try {
    const form = await req.formData();
    const v = form.get("image");
    image = v instanceof File ? v : null;
  } catch {
    return fail(400, "bad_form");
  }
  if (!image || image.size === 0) return fail(400, "no_image");
  if (image.size > MAX_BYTES) return fail(413, "too_large");
  const bytes = new Uint8Array(await image.arrayBuffer());
  if (!looksLikeImage(bytes)) return fail(415, "not_an_image");

  const out = new FormData();
  out.append("image", new Blob([bytes], { type: "image/jpeg" }), "photo.jpg");
  try {
    return relay(await callApi("/v1/analyze", { method: "POST", body: out }), "/v1/analyze");
  } catch (e) {
    console.error("analyze proxy:", e instanceof Error ? e.message : "error");
    return fail(503, "not_configured");
  }
}
