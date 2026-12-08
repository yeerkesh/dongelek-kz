# Dongelek.kz

A web platform for posting and managing **car sale ads** in Kazakhstan: users publish ads with photos
and specifications, search and filter the catalogue, write to sellers and get replies. The site has
three interface languages (RU / EN / KZ) and an admin panel with roles.

> Final project of the course **Basics of Information Systems** — KBTU, School of Information
> Technologies and Engineering, fall 2026-2027.
> **Team:** Yessimbek Yerkebulan, Bissengali Yerassyl. **Instructor:** Smaiyl Assel Maralbaikyzy.

**Stack:** Angular 21 (TypeScript) · Django 6.1 + Django REST Framework · JWT (SimpleJWT) · SQLite.

## What the project can do

| Exam requirement | What is implemented |
|---|---|
| **More than 5 functions** | registration and login (JWT), profile, ads with photos and specifications (create / edit / delete), "my ads", messages with replies and an unread counter, "show phone" button, view counter, seller pages |
| **Multilanguage** | Russian, English and Kazakh; the language is chosen in the menu and remembered; all texts, errors and form hints are translated (266 phrases) |
| **Search** | one search box over **three kinds of data**: ads, brands and sellers; Cyrillic and Latin, case does not matter; the catalogue also has brand and price filters |
| **Admin panel** | CRUD for brands, users and ads, moderation of messages, statistics dashboard; **roles** (admin / user), blocking of users; pages and API are closed for non-admins |
| **AI assistant** (extra) | a chat window on every page: the buyer describes the car in plain words (RU / EN / KZ), the assistant turns it into filters, shows **real ads from our database** and explains why each one fits; Google Gemini when a key is set, a built-in word parser otherwise |

Also: validation of every form (the server checks it too), protection against password guessing, tests.
Diagrams (Use-Case, ER, architecture, login) are in [`docs/diagrams`](docs/diagrams), the security
report is in [`SECURITY.md`](SECURITY.md).

## Requirements

- **Python 3.12 or newer** (`python --version`)
- **Node.js 20.19+ or 22.12+** (`node -v`) and npm
- Git, Windows PowerShell (the commands for macOS / Linux are almost the same)

## 1. Get the code and start the backend

```powershell
git clone https://github.com/yeerkesh/dongelek-kz.git
cd dongelek-kz\webdevdj

python -m venv .venv
# if PowerShell says "running scripts is disabled", run once in this window:
#   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt
python manage.py migrate          # creates the database and 64 car brands
python manage.py seed_demo        # demo accounts, 41 ads with photos (21 photographed in Kazakhstan), one conversation (safe to repeat)
python manage.py seed_demo --refresh   # also puts the newest photos and descriptions on the demo ads
python manage.py runserver
```

The API runs at <http://127.0.0.1:8000>. Leave this window open.

## 2. Start the website (second terminal)

```powershell
cd dongelek-kz\Angular
npm install
npx ng serve
```

Open <http://localhost:4200>. The Angular dev server sends all `/api/...` requests to the backend
(`Angular/proxy.conf.json`), so nothing else has to be configured.

> **Install packages only when the servers are stopped** (Ctrl+C). Running `pip install` or
> `npm install` while a server is running makes it restart in the middle of the installation and
> print confusing errors.

## 3. Demo accounts

Created by `python manage.py seed_demo`. They are only for a local demonstration (the command refuses
to run on a hosting).

| Role | Login | Password | What to show |
|---|---|---|---|
| Admin | `admin` | `Admin-Demo-2026!` | admin panel (the "Admin panel" link in the menu) |
| User | `aidar` | `Aidar-Demo-2026!` | has 6 ads and an unread message from Dana |
| User | `dana` | `Dana-Demo-2026!` | has 5 ads, can write to Aidar |
| User | `timur` | `Timur-Demo-2026!` | has 5 ads (Prado, Elantra, L200, Granta, Tesla) |
| User | `aliya` | `Aliya-Demo-2026!` | has 4 ads (Sportage, Polo, RAV4, Carnival) |

The demo photos are from Wikimedia Commons under free licences, see [`docs/PHOTO_CREDITS.md`](docs/PHOTO_CREDITS.md).

New users can register on the "Sign up" page (the password must not be too simple).

## AI assistant: how to turn on Gemini (optional)

Without any setup the assistant works in the **basic mode** (it understands budget, body type, year,
gearbox, drive, fuel and city in RU / EN / KZ). For the **AI mode**:

1. Open https://aistudio.google.com/apikey, sign in with a Google account and press **Create API key**
   (free, no card needed for the free tier).
2. Create the file `webdevdj\.env` (next to `manage.py`) with one line:
   ```
   GEMINI_API_KEY=paste-your-key-here
   ```
   The file is in `.gitignore`: **never commit it and never paste the key into a chat**.
3. Restart `runserver`. The assistant window now shows a green "Gemini" badge.

Optional: `GEMINI_MODEL=gemini-3.5-flash-lite` (the default) can be changed to another model from AI Studio.
If Gemini does not answer (no internet, limit reached), the assistant switches to the basic mode by itself.

## Design

- All colours, radii and shadows are CSS variables in `Angular/src/styles.css` (one place to change the look).
  Palette: warm off-white background `#f8f5ef`, dark warm ink `#1f1b18`, one tomato-red accent `#b8381f` for prices and main buttons.
- Font: Archivo (Google Fonts), a broad, firm face that suits cars.
- Icons: line icons from Lucide (ISC licence) in `components/icon/icon.component.ts`, used as `<app-icon name="search" />`. No emoji in the interface.
- Home page: a big search block (brand, price from/to), live numbers (ads, cities, brands), body-type chips and sorting.
- A 3D car on the home page (Mercedes-Benz S-Class W223 Brabus, Google model-viewer + three.js, loaded only on that page): drag to spin it, three paint colours. The model is compressed to 4.5 MB and saved in the browser (Cache Storage) after the first visit, so later visits load it without the network. See docs/PHOTO_CREDITS.md.
- Car cards: big photo, price first, year / mileage / fuel as small facts, city on the photo; cards lift on hover.
- Car page: photos on the left, a sticky card with the price and the seller on the right; on a phone the card goes under the photos.
- Works from 390px (phone) to wide screens; animations are turned off when the system asks for reduced motion.

## 4. Tests

```powershell
cd dongelek-kz\webdevdj
python manage.py test        # 56 tests, about 2 seconds, a temporary database is used
python security_check.py     # 35 attacks on our own API (guessing passwords, forged tokens, ...)
```

The tests cover: registration and password rules, login / refresh / logout, roles and access control,
"nobody reads other people's messages", validation limits of all forms, ads and hidden phone numbers,
messages and the unread counter, search (also Cyrillic), the whole admin API, request limits, the
AI assistant (both modes, with a fake Gemini) and the demo data. Expected result: `OK` with no failures. `security_check.py` ends with
`RESULT: 35 attacks blocked, 0 worked.`

## 5. Demo scenario (about 6 minutes)

| # | Action | Expected result |
|---|---|---|
| 1 | Open the site as a guest, use the brand and price filters | the ads are filtered |
| 2 | Type `camry`, then `2019`, then `almaty` in the search box | ads, brands and sellers are found |
| 3 | Switch the language RU → EN → KZ | the whole interface and the texts change, the choice is kept after F5 |
| 4 | Open an ad, press "Show phone" | the number appears (hidden before) |
| 5 | Log in as `aidar` | the name is in the menu, the red counter on "Messages" shows 2 |
| 6 | Open "Messages" → the conversation → write a reply | the reply appears, the counter disappears |
| 7 | "Post an ad": try year `2030` or a price `-15` | the field is red, the button is disabled |
| 8 | Post a correct ad with specifications and a photo link | the ad appears in "My ads" and in the catalogue |
| 9 | Open "Profile", change the phone and city | the data is saved |
| 10 | Log in as `admin` → "Admin panel" | statistics, ads, brands, users, messages |
| 11 | Admin: add a brand, make a user an admin, block a user, delete a message | all CRUD actions work |
| 12 | Admin: try to block or delete yourself; try to delete a brand that has ads | refused with a clear message |
| 13 | Log in as `aidar` and open `/admin-panel` | redirected to the home page (no access) |
| 14 | Enter 11 wrong passwords in a row | after the 10th the site says "Too many attempts" |
| 15 | Press "AI assistant" (bottom right) and write `семейный кроссовер до 17 млн, автомат` | real ads with a reason for each, the understood filters as chips |
| 16 | Continue: `а с пробегом до 30 тыс?`, then switch to EN and ask `cheap sedan` | the assistant keeps the earlier conditions and answers in English |

## 6. API overview

| Address | Who | Purpose |
|---|---|---|
| `POST /api/register/`, `/api/login/`, `/api/refresh/`, `/api/logout/` | everybody | accounts and tokens |
| `GET/PUT /api/profile/` | logged in | own profile |
| `GET /api/cars-cbv/`, `/api/cars-cbv/<id>/` | everybody | ads (list and one ad) |
| `POST /api/cars-cbv/`, `PUT/DELETE /api/cars-cbv/<id>/` | logged in, **owner only** for PUT / DELETE | create, edit, delete an ad |
| `GET /api/cars-cbv/<id>/phone/` | everybody (limited) | the "Show phone" button |
| `GET /api/brands/` | everybody | list of brands |
| `GET /api/search/?q=` | everybody | search over ads, brands, sellers |
| `GET /api/sellers/<id>/` | everybody | public page of a seller |
| `GET /api/my-cars/` | logged in | own ads |
| `POST /api/messages/`, `GET /api/conversations/`, `/api/conversations/<ad>/<user>/`, `/api/unread-count/` | logged in | messages |
| `GET/POST /api/assistant/` | everybody (15 questions a minute) | AI assistant: `{"message", "lang", "filters"}` → reply, filters, cars with reasons |
| `/api/manage/stats|brands|cars|users|messages/` | **admin only** | the admin panel |

## 7. Security in short

Secrets are read from environment variables (no keys in the code), tokens are signed JWTs (30 minutes,
cancelled on logout), roles are checked on the server, every form is validated on the server, the number
of requests is limited, passwords are stored as hashes and must not be weak, packages are updated and
checked with `pip-audit` / `npm audit`. Details, the list of attacks and honest limits are in
[`SECURITY.md`](SECURITY.md).

## 8. Diagrams

| Use-Case diagram | ER diagram |
|---|---|
| ![Use-Case diagram](docs/diagrams/01_use_case.png) | ![ER diagram](docs/diagrams/02_er_diagram.png) |

The sources (`.puml`) can be opened at <https://www.plantuml.com/plantuml/>. The folder also has the
system architecture and the login sequence.

## 9. Project structure

```
dongelek-kz/
├── Angular/                     # the website (Angular 21)
│   ├── proxy.conf.json          # sends /api to the backend while developing
│   └── src/app/
│       ├── components/          # pages: home, car-detail, post-car, messages, chat, profile, search, seller, admin/...
│       ├── services/            # auth, cars, messages, search, admin, i18n (all HTTP requests are here)
│       ├── interceptors/        # adds the JWT to requests and refreshes it
│       ├── guards/              # protects pages (logged in / admin)
│       ├── i18n/translations.ts # all texts in RU / EN / KZ
│       └── validation.ts        # limits of the forms (the same numbers as on the server)
├── webdevdj/                    # the server (Django)
│   ├── api/
│   │   ├── models.py            # User (Django), Profile, CarBrand, Car, CarImage, Message
│   │   ├── views.py             # accounts, ads, messages, search, assistant
│   │   ├── assistant.py         # AI assistant: word parser, search, Gemini
│   │   ├── demo_photos.py       # photo links of the demo ads
│   │   ├── admin_api.py         # API of the admin panel
│   │   ├── serializers.py       # data format and checks
│   │   ├── validators.py        # limits of all fields
│   │   ├── throttles.py         # request limits
│   │   ├── tests.py             # 56 automatic tests
│   │   ├── migrations/          # includes the list of 64 brands
│   │   └── management/commands/seed_demo.py
│   ├── security_check.py        # 35 attacks on our API
│   ├── .env.example             # settings for a hosting (and GEMINI_API_KEY)
│   └── requirements.txt
├── docs/diagrams/               # Use-Case, ER, architecture, login sequence
├── SECURITY.md
└── README.md
```

## 10. Problems and solutions

| Problem | Solution |
|---|---|
| The login page says **"Server error. Check that the backend is running and the migrations are applied"** | The backend is not running, or `python manage.py migrate` was not executed. Start `runserver` in the `webdevdj` folder and run `migrate` |
| `no such table: token_blacklist_...` in the backend window | Run `python manage.py migrate` |
| `ng` is not recognized | Use `npx ng serve` |
| A long list of errors right after `pip install` / `npm install` | The server was running during the installation. Stop both servers, finish the installation, start them again |
| Forgot a password | `python manage.py changepassword <login>` |
| "Port is already in use" | Another copy is running. Close it or use `python manage.py runserver 8001` (and change the port in `Angular/proxy.conf.json`) |
| All sessions were lost after an update | The secret key changed: log in again |
| Photos from other sites do not load | Photos are links to other sites: they need the internet and the link must stay available |

## 11. Known limits

- Photos are added **by link** (file upload is not implemented yet).
- The AI mode needs the internet and a free Gemini key; the free tier has daily limits and Google may use
  the questions to improve its products, so the chat says "do not write personal data". Without a key
  (or offline) the assistant answers in the basic mode.
- SQLite is used: it is enough for a demonstration, a bigger site would need PostgreSQL.
- The list of ads is not paged and the search reads all ads: fine for hundreds of ads.
- The site is not published online; for a hosting follow [`SECURITY.md`](SECURITY.md) and `webdevdj/.env.example`.
