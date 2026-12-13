// Prepares the user's photo in the browser before it is sent anywhere.
// Redrawing it on a canvas shrinks it (a 12 MP phone photo is 4 MB or more, above
// the 4.5 MB request limit of the hosting) and drops every EXIF field, GPS included.

export const MAX_SIDE = 1600;
const QUALITY = 0.85;
const MAX_INPUT_BYTES = 40 * 1024 * 1024;

export type Photo = { blob: Blob; url: string; width: number; height: number };

async function decode(file: File): Promise<ImageBitmap | HTMLImageElement> {
  try {
    // Applies the EXIF rotation, so a portrait photo stays upright.
    return await createImageBitmap(file, { imageOrientation: "from-image" });
  } catch {
    // Safari decodes some formats (HEIC) only through an <img>.
    const url = URL.createObjectURL(file);
    try {
      const img = new Image();
      img.decoding = "async";
      img.src = url;
      await img.decode();
      return img;
    } finally {
      URL.revokeObjectURL(url);
    }
  }
}

export async function preparePhoto(file: File): Promise<Photo> {
  if (!file.type.startsWith("image/") && !/\.(heic|heif)$/i.test(file.name)) throw new Error("not_an_image");
  if (file.size > MAX_INPUT_BYTES) throw new Error("too_large");
  const src = await decode(file);
  const w0 = "naturalWidth" in src ? src.naturalWidth : src.width;
  const h0 = "naturalHeight" in src ? src.naturalHeight : src.height;
  if (!w0 || !h0) throw new Error("empty_image");
  const scale = Math.min(1, MAX_SIDE / Math.max(w0, h0));
  const width = Math.round(w0 * scale);
  const height = Math.round(h0 * scale);
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("no_canvas");
  ctx.imageSmoothingQuality = "high";
  ctx.drawImage(src, 0, 0, width, height);
  if ("close" in src) src.close();
  const blob = await new Promise<Blob | null>((ok) => canvas.toBlob(ok, "image/jpeg", QUALITY));
  if (!blob) throw new Error("encode_failed");
  return { blob, url: URL.createObjectURL(blob), width, height };
}
