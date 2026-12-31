# PapaBear Shop CRM

Flutter PWA for the shop: reception and owner logins, bookings, bills, cash, attendance, leave, stock, salary and reports. All data comes from the shop CRM API (`/api/crm/v1`).

## Run

```bash
flutter run -d chrome
```

The app talks to `https://adminpapa.papabear4u.com/api/crm/v1`. To use another server (for example staging):

```bash
flutter run -d chrome --dart-define=CRM_API_URL=https://staging.example.com/api/crm/v1
```

Installable PWA:

```bash
flutter build web
```

Serve the `build/web` folder over HTTPS. The app uses `standalone` display in `web/manifest.json`.

## Logins

Sign in with the email and password of a CRM login (ask the shop owner). The app opens the counter for `receptionist` logins and the office for `owner` logins. The token is kept on the device until sign out.

## Layout

- `lib/features/receptionist/` — every desk screen, including waiting list, day close, bill, customer, stock item and today’s reports.
- `lib/features/owner/` — dashboard, sales, expenses, profit, staff, salary, all reports, each settings page and the activity log.
- `lib/core/` — theme, shell and the ledger modal.
- `lib/data/api/` — API client and JSON mappers.
- `lib/data/crm/` — Riverpod shop state, loaded from the API. Every save calls the API, then loads the branch again.
- `docs/` — API spec, endpoint list and gap report PDFs, with the scripts that build them.

Reception routes start at `/reception`. Owner routes start at `/owner`. The menu lists every page for that login.
