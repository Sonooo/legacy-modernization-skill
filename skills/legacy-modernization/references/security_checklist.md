# Modernization Security & Compatibility Checklist

Derived from real-world legacy modernization findings:

- [ ] **No hardcoded secrets in source** — move API keys, payment gateway creds (`BRAINTREE_*`), DB URIs, SMTP creds, and JWT secrets to environment variables + `.env.example`.
- [ ] **Sensitive paths excluded from scanning/AI context** — list `.env`, keys, and PII directories in `sensitive_data_paths`.
- [ ] **Prevent mass assignment** — replace `$set: req.body` / `_.extend(doc, fields)` with strict validated DTO whitelists (prevent privilege escalation such as `role: 1`).
- [ ] **Strong password hashing with zero-downtime migration** — replace HMAC-SHA256 / MD5 / deprecated `uuid/v1` salts with `bcrypt` or `argon2`. If existing users remain in the DB, support legacy verification as a fallback and transparently upgrade to `bcrypt` on successful sign-in.
- [ ] **Explicit CORS allowlist** — support configured `FRONTEND_URL` (comma-separated) + local dev origins (`localhost:*`) + preview/prod domains (`https://*.vercel.app`). Never break cross-port local dev or production frontend-to-backend calls.
- [ ] **Safe HTTP cookies** — use `httpOnly: true`, `sameSite: 'lax'`, `secure` in production, and numeric `maxAge` (not invalid `expire: new Date() + 9999`).
- [ ] **Safe query sorting & inputs** — allowlist query params like `sortBy` and validate numeric limits.
- [ ] **Error handling hygiene** — always `return` after sending error responses (avoid `ERR_HTTP_HEADERS_SENT`), avoid undefined variables in error branches, and never save non-token error payloads into client `localStorage`.
- [ ] **Route & schema correctness** — inspect multi-line routes for missing `/` prefixes and enum typos (e.g., `"Recieved"` → `"Received"`).
