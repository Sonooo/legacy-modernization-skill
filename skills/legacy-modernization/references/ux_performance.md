# UI, UX & Performance Elevation Rubric

Modernization is **not** a 1:1 port of dated screens. Keep **business logic 100% unchanged**, while delivering a measurably better experience:

## UI / UX Standards
- [ ] Clean sticky navigation with active view states and live counters (e.g., cart badge).
- [ ] Responsive grids and mobile-friendly layouts across storefront and admin views.
- [ ] Real-time search and category filter chips (memoized with `useMemo`).
- [ ] Clear loading, empty, and error states with one-click **Retry** actions.
- [ ] Inline validation and submit-button disabled states during async requests.
- [ ] **Inline Confirm / Cancel** guards on destructive actions (deletes) instead of instant deletion or jarring `window.confirm`.
- [ ] **Role-gated views** implemented completely (e.g., Admin Dashboard visible for `role === 1` with KPIs, category/product CRUD, stock badges, and color-coded order fulfillment statuses).
- [ ] Zero full-page reloads on checkout/cart updates — refresh cleanly via React state callbacks.

## Performance Standards
- [ ] Dynamic client-only imports (`next/dynamic` with `ssr: false`) for browser-only libraries (e.g., Braintree Drop-In).
- [ ] SSR-safe `window` / `localStorage` guards in all shared helpers.
- [ ] Exclude heavy binary fields (e.g., product `photo` buffers) from list queries via `.select('-photo')`.
- [ ] Use `select: false` for sensitive fields (`passwordHash`, legacy `encry_password`, `salt`).
- [ ] Cache initialized serverless app instances (e.g., NestJS + Express adapter on Vercel) across warm invocations.
