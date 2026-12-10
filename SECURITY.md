# Security Policy

## Reporting a vulnerability

Please do not open a public issue for security problems. Use GitHub's
[private vulnerability reporting](../../security/advisories/new) for this repository instead.

Include what you found, how to reproduce it, and its possible impact. I aim to reply within 7 days.

## How user data is handled

- Uploaded photos are processed in memory and are never written to disk, logs or a database.
- EXIF metadata (including GPS location) is stripped in the browser before upload and again on the server.
- The model API is private and reachable only through the web app's server, which applies rate limiting.
