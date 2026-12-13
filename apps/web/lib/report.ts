// The WhatsApp report: one picture drawn on the phone (photo, damage outlines, verdict,
// method and cost) and handed to the phone's share sheet. Nothing is uploaded for it.

import type { Advice, Damage } from "./api-types";
import type { Dict, Lang } from "./i18n";
import type { Photo } from "./image";

export type ReportInput = {
  lang: Lang;
  t: Dict;
  photo: Photo;
  damages: Damage[];
  carLine: string;
  partLine: string;
  advice: Advice;
  costLine: string | null;
};

const W = 1080, H = 1350, PAD = 64;
const FONT = '"Readex Pro Variable", system-ui, sans-serif';

function wrap(ctx: CanvasRenderingContext2D, text: string, maxW: number): string[] {
  const words = text.split(" ");
  const lines: string[] = [];
  let cur = "";
  for (const w of words) {
    const next = cur ? cur + " " + w : w;
    if (ctx.measureText(next).width > maxW && cur) { lines.push(cur); cur = w; } else cur = next;
  }
  if (cur) lines.push(cur);
  return lines;
}

async function loadImage(url: string): Promise<HTMLImageElement> {
  const img = new Image();
  img.src = url;
  await img.decode();
  return img;
}

export async function drawReport(r: ReportInput): Promise<Blob> {
  const { t } = r;
  try {
    await Promise.all([document.fonts.load(`700 40px ${FONT}`), document.fonts.load(`400 28px ${FONT}`)]);
  } catch {
    /* system font is fine */
  }
  const c = document.createElement("canvas");
  c.width = W;
  c.height = H;
  const ctx = c.getContext("2d")!;
  const rtl = r.lang === "ar";
  ctx.direction = rtl ? "rtl" : "ltr";
  const x0 = rtl ? W - PAD : PAD;
  ctx.textAlign = "start";

  ctx.fillStyle = "#0f1115";
  ctx.fillRect(0, 0, W, H);

  // header: the logo on one side, the title on the other
  ctx.textBaseline = "alphabetic";
  ctx.direction = "ltr";
  ctx.textAlign = "left";
  ctx.font = `700 44px ${FONT}`;
  const lw = ctx.measureText("fabrika").width, dw = ctx.measureText(".").width;
  const lx = rtl ? PAD : W - PAD - lw - dw;
  ctx.fillStyle = "#f2f4f7";
  ctx.fillText("fabrika", lx, 104);
  ctx.fillStyle = "#ff6b2c";
  ctx.fillText(".", lx + lw, 104);
  ctx.direction = rtl ? "rtl" : "ltr";
  ctx.textAlign = "start";
  ctx.fillStyle = "#f2f4f7";
  ctx.font = `700 44px ${FONT}`;
  ctx.fillText(t.result.reportTitle, x0, 104);
  ctx.fillStyle = "#a3aab6";
  ctx.font = `400 26px ${FONT}`;
  ctx.fillText(new Date().toLocaleDateString(rtl ? "ar-EG" : "en-GB", { day: "numeric", month: "long", year: "numeric" }), x0, 146);

  // photo with the confirmed damages outlined
  const img = await loadImage(r.photo.url);
  const boxY = 180, boxH = 600, boxW = W - 2 * PAD;
  const s = Math.min(boxW / img.width, boxH / img.height);
  const pw = img.width * s, ph = img.height * s, px = (W - pw) / 2, py = boxY + (boxH - ph) / 2;
  ctx.save();
  ctx.beginPath();
  ctx.roundRect(PAD, boxY, boxW, boxH, 28);
  ctx.fillStyle = "#000";
  ctx.fill();
  ctx.clip();
  ctx.drawImage(img, px, py, pw, ph);
  ctx.lineWidth = 5;
  ctx.strokeStyle = "#ff6b2c";
  ctx.fillStyle = "rgba(255,107,44,0.25)";
  for (const d of r.damages) {
    for (const poly of d.polygons) {
      ctx.beginPath();
      poly.forEach(([x, y], i) => (i ? ctx.lineTo(px + x * pw, py + y * ph) : ctx.moveTo(px + x * pw, py + y * ph)));
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    }
  }
  ctx.restore();

  // car and part
  let y = boxY + boxH + 64;
  ctx.fillStyle = "#f2f4f7";
  ctx.font = `700 38px ${FONT}`;
  ctx.fillText(r.partLine, x0, y);
  y += 46;
  ctx.fillStyle = "#a3aab6";
  ctx.font = `400 28px ${FONT}`;
  ctx.fillText(r.carLine, x0, y);

  // verdict
  y += 44;
  const a = r.advice;
  const verdict = a.method ? (a.keeps_factory_paint ? t.result.fabrika : t.result.notFabrika) : t.result.pending;
  const vColor = a.method ? (a.keeps_factory_paint ? "#3ccf8e" : "#ffb547") : "#a3aab6";
  ctx.font = `700 34px ${FONT}`;
  const vw = Math.min(ctx.measureText(verdict).width + 56, W - 2 * PAD);
  ctx.fillStyle = vColor + "26";
  ctx.beginPath();
  ctx.roundRect(rtl ? W - PAD - vw : PAD, y, vw, 68, 34);
  ctx.fill();
  ctx.fillStyle = vColor;
  ctx.fillText(verdict, rtl ? W - PAD - 28 : PAD + 28, y + 46);
  y += 120;

  // method and cost
  const rows: [string, string][] = [];
  if (a.method) rows.push([t.result.method, t.method[a.method] || a.method]);
  rows.push([t.result.depth, t.depthName[a.depth]]);
  if (r.costLine) rows.push([t.result.cost, r.costLine]);
  for (const [k, v] of rows) {
    ctx.fillStyle = "#a3aab6";
    ctx.font = `400 26px ${FONT}`;
    ctx.fillText(k, x0, y);
    ctx.fillStyle = "#f2f4f7";
    ctx.font = `600 30px ${FONT}`;
    ctx.textAlign = "end";
    ctx.fillText(v, rtl ? PAD : W - PAD, y);
    ctx.textAlign = "start";
    y += 52;
  }

  // footer
  ctx.fillStyle = "#6b7280";
  ctx.font = `400 22px ${FONT}`;
  for (const line of wrap(ctx, t.result.disclaimer, W - 2 * PAD)) {
    ctx.fillText(line, x0, H - 70);
  }
  ctx.direction = "ltr";
  ctx.textAlign = rtl ? "left" : "right";
  ctx.fillText(location.host, rtl ? PAD : W - PAD, H - 34);

  const blob = await new Promise<Blob | null>((ok) => c.toBlob(ok, "image/jpeg", 0.9));
  if (!blob) throw new Error("report_encode_failed");
  return blob;
}

/** Opens the phone's share sheet (WhatsApp is one tap from there); else downloads the image. */
export async function shareReport(blob: Blob, title: string): Promise<"shared" | "downloaded" | "cancelled"> {
  const file = new File([blob], "fabrika-report.jpg", { type: "image/jpeg" });
  if (navigator.canShare?.({ files: [file] })) {
    try {
      await navigator.share({ files: [file], title });
      return "shared";
    } catch (e) {
      if (e instanceof DOMException && e.name === "AbortError") return "cancelled";
    }
  }
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "fabrika-report.jpg";
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
  return "downloaded";
}
