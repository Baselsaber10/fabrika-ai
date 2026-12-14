# apps/web: the Fabrika AI web app

Mobile-first Next.js app, in Egyptian Arabic (right to left) and English, with a night and a day look.
A car owner who was just hit photographs the damage and gets the damage, the repair method,
whether the car keeps its factory paint ("fabrika"), an approximate cost and a report to share on WhatsApp.

## The flow

| Route | Screen |
|---|---|
| `/` | Welcome: the hook over the car's silhouette, and the way in. Accounts are shown as coming soon. |
| `/start` | Take or pick a photo. The check starts in the background right away. |
| `/car` | Make, model, year and colour (43 makes sold in Egypt, searchable in Arabic and English). |
| `/part` | 3D car on a turntable: spin it, tap the damaged panel, or pick from the list. |
| `/scan` | The photo with the damages outlined; the user confirms suggestions or adds what was missed. |
| `/result` | Follow-up questions from the API, the verdict, method, damage depth and cost; share the report. |
| `/workshops` | Opens Google Maps on the kind of workshop the repair needs. |

## How it talks to the model API

The browser only calls this app's own routes; the API key never reaches it.

```
browser ──► /api/analyze, /api/advise (this app, server side) ──► FABRIKA_API_URL /v1/... with X-API-Key
```

The proxy routes refuse calls from other websites, check the photo's bytes are really a JPEG, PNG or WebP,
cap sizes, pass on only the fields the API knows, and answer errors with a short code, never the API's text.

## Privacy

- The photo is redrawn on the phone before upload: shrunk to 1600 px (about 400 KB) and stripped of every EXIF field, GPS included.
- The photo stays in memory; nothing is stored on the server by this app.
- The report image is drawn on the phone and handed to the phone's share sheet.
- The language, the look and (when the user ticks the box) the car are kept in the phone's local storage.

## Security headers

`next.config.ts` sets a strict Content-Security-Policy (everything from this site only; the font is self-hosted),
HSTS, `X-Frame-Options: DENY`, `nosniff`, a Referrer-Policy and a Permissions-Policy.

## Run it

```bash
cp .env.example .env.local   # then set FABRIKA_API_KEY
npm ci
npm run dev
```

## The 3D car

`public/car/` holds the car model (glTF) and its textures. The model is a royalty-free CGTrader asset licensed for use
in the app, not for redistribution, so it is not in git: deployment downloads it from a private store before the build.
Without it the part picker shows a message and the list of parts still works.

Each body panel of the model is its own UV island, so `components/Car3D.tsx` labels every triangle with a panel id
after loading; the paint colour and the highlight are applied in the shader.

## Photos

`public/img/` holds Unsplash photos (free for commercial use under the Unsplash License), with logos, badges and number
plates removed. See `public/img/CREDITS.md`.
