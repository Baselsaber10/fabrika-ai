// POST /api/advise: the car, the part, the confirmed damages and the answers in,
// the repair plan out. Only the fields the API knows are passed on.

import { FAMILIES, SIZES } from "@/lib/api-types";
import { callApi, fail, limited, relay, sameOrigin } from "@/lib/server/proxy";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const PARTS = new Set([
  "front_bumper", "rear_bumper", "hood", "trunk", "roof", "front_fender", "rear_quarter_panel",
  "front_door", "rear_door", "rocker_panel", "mirror", "headlight", "tail_light", "windshield", "rear_window", "side_window",
]);
const SIDES = new Set(["left", "right", "center"]);
const QUESTIONS = ["door_open", "visible_inside", "paint_cracked", "nail_catches"] as const;

const text = (v: unknown, max: number) => (typeof v === "string" && v.trim().length > 0 && v.length <= max ? v.trim() : null);

function clean(raw: unknown) {
  if (!raw || typeof raw !== "object") return null;
  const b = raw as Record<string, unknown>;
  const car = (b.car || {}) as Record<string, unknown>;
  const make = text(car.make, 40), model = text(car.model, 40);
  const year = Number(car.year);
  if (!make || !model || !Number.isInteger(year) || year < 1950 || year > 2100) return null;
  if (typeof b.part !== "string" || !PARTS.has(b.part)) return null;
  const side = typeof b.side === "string" && SIDES.has(b.side) ? b.side : "center";
  if (!Array.isArray(b.damages) || b.damages.length > 20) return null;
  const damages = [];
  for (const d of b.damages as Record<string, unknown>[]) {
    if (!d || !FAMILIES.includes(d.family as never) || !SIZES.includes(d.size_level as never)) return null;
    damages.push({ family: d.family, size_level: d.size_level });
  }
  const a = (b.answers || {}) as Record<string, unknown>;
  const answers: Record<string, boolean | null> = {};
  for (const q of QUESTIONS) answers[q] = typeof a[q] === "boolean" ? (a[q] as boolean) : null;
  return { car: { make, model, year }, part: b.part, side, damages, answers };
}

export async function POST(req: Request) {
  if (!sameOrigin(req)) return fail(403, "forbidden");
  if (limited(req, 60)) return fail(429, "busy");
  const raw = await req.text();
  if (raw.length > 8_000) return fail(413, "too_large");
  let body;
  try {
    body = clean(JSON.parse(raw));
  } catch {
    body = null;
  }
  if (!body) return fail(422, "invalid_input");
  try {
    return relay(await callApi("/v1/advise", { method: "POST", body: JSON.stringify(body), json: true }), "/v1/advise");
  } catch (e) {
    console.error("advise proxy:", e instanceof Error ? e.message : "error");
    return fail(503, "not_configured");
  }
}
