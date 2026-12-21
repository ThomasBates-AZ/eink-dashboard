# E-ink dashboard for the reTerminal E1001

A small Docker app that turns a Seeed Studio reTerminal E1001 (7.5" black-and-white e-paper) into a family dashboard: shared iCloud calendar, weather, news headlines, countdowns, and more. Everything is set up from a web page; there are no config files to edit.

![layout](docs/preview.png)

## How it works

The reTerminal runs the open-source **TRMNL firmware**. On each wake-up it asks a server for an image, draws it, and goes back to sleep. This app *is* that server ("bring your own server"), running on your NAS. It renders an 800×480 1-bit PNG from the panels you pick.

```
reTerminal  --(every 15 min)-->  NAS :8080 /api/display  -->  dashboard PNG
browser     ----------------->   NAS :8080 /              -->  settings + live preview
```

## 1. Run it on the Synology NAS

You need **Container Manager** (Package Center) on DSM 7.2 or later.

1. In File Station, create a folder `docker/eink-dashboard` and copy this repository into it, so that `Dockerfile` and `docker-compose.yml` sit directly inside it. Also create an empty `data` folder inside it.
   - Or, over SSH: `cd /volume1/docker && git clone https://github.com/ThomasBates-AZ/eink-dashboard.git && mkdir eink-dashboard/data`
2. Open **Container Manager → Project → Create**.
   - Project name: `eink-dashboard`
   - Path: `/volume1/docker/eink-dashboard`
   - Source: *Use existing docker-compose.yml*
3. Optional: edit the compose file in the wizard to set `UI_PASSWORD` (protects the settings page).
4. Click through to **Done**. The first build takes a couple of minutes.
5. Open `http://<nas-ip>:8080` in a browser. You should see the settings page and a preview.

To update later:
1. Get the new files into `/volume1/docker/eink-dashboard`: over SSH run `cd /volume1/docker/eink-dashboard && git pull`, or download the ZIP from GitHub and copy its contents over the old files (keep your `data` folder).
2. In Container Manager → **Project**, select `eink-dashboard`, choose **Action → Stop**, then **Action → Build** (this rebuilds the image from the new files), then **Start**.
3. Reload the settings page in your browser. The version number at the bottom tells you which build you're running.

> Give the NAS a fixed IP address (DHCP reservation in your router), because the display stores the address.

## 2. Flash the reTerminal with TRMNL firmware

1. Connect the reTerminal to a computer with USB-C, using Chrome or Edge.
2. Go to the TRMNL web flasher (https://usetrmnl.com/flash), pick **reTerminal E1001**, and install firmware 1.6.7 or newer.
   Seeed's own flasher with "Erase flash + flash" works too. See Seeed's guide: https://wiki.seeedstudio.com/reterminal_e10xx_trmnl/
3. After it reboots, the display shows Wi-Fi setup instructions. On your phone, join the Wi-Fi network whose name contains **TRMNL**.
4. In the page that opens, tap **Advanced Settings** and set the **API server** to `http://<nas-ip>:8080`, with no trailing slash.
5. Tap **Back**, choose your **2.4 GHz** Wi-Fi network (5 GHz won't work), enter the password, and connect.

The display registers itself automatically and shows the dashboard within a minute. The settings page shows when it last checked in, its battery level and Wi-Fi strength.

## 3. Set it up in the browser

Open `http://<nas-ip>:8080` and press **Save** after changes. The preview shows exactly what the display will show on its next wake-up; press a button on the device to refresh it right away.

- **Pages:** add as many pages as you like, each with its own arrangement and panels. The *One panel, full screen* arrangement shows a single panel 1.5× larger (the calendar switches to two columns). Dots in the top bar show which page is on screen.
- **Full-screen layouts:** four arrangements draw the whole screen themselves, so there are no spots to fill: *Today* (weather beside a timeline of today's events), *Week ahead* (one column per day with weather and events), *Six tiles* (weather, next countdown, next event, scores, packages, shopping list, air quality or sunset, whichever have data) and *Big countdown*.
- **Settings page:** the preview sits in a picture of the display on the left, with settings in tabs on the right (Pages, Display, Sources, Lists). Every dropdown is sorted alphabetically, except alert levels and trivia difficulty, which keep their natural order.
- **Cities:** search and add cities. The first one is the "main" city for weather, sunrise/sunset and air quality.
- **Calendar:** your Apple ID email and an **app-specific password** (account.apple.com → Sign-In and Security → App-Specific Passwords). Press *Connect and list calendars* and tick the shared calendar. Shared calendars that other people own show up here too.
- **Countdowns:** add as many dates as you like. Tick *Every year* for birthdays and anniversaries.
- **News:** any RSS/Atom feed. Defaults are AP, NPR and azfamily.com (Phoenix).
- **Shopping list (Home Assistant):** your Home Assistant address and a long-lived access token (Profile → Security). Press *Connect and list to-do lists* and pick one. For the **Alexa shopping list**, Home Assistant 2026.7+ with the built-in **Alexa Devices** integration exposes it as `todo.alexa_shopping_list` (or similar). Any other Home Assistant list works too.
- **Display:** refresh interval, overnight sleep (saves battery), units, time zone, and text:
  - **Font:** Inter (default), Atkinson Hyperlegible, Fira Sans, Lato or Liberation Sans, all bundled.
  - **Bolder text** (on by default): draws every text one weight heavier, because thin strokes break up on a black-and-white panel.
  - **Smooth text (4 shades of gray):** anti-aliased text sent as a 2-bit grayscale PNG. Recommended if your firmware shows it correctly; switch it off if the screen looks blotchy.

## Pages and the buttons

Each button press wakes the display, which asks the server for an image. The TRMNL firmware tells the server why it woke up (`Update-Source` header), and a button wake moves to the next page. Expect about 10 seconds from press to new page: the display has to join Wi-Fi, download the image and redraw.

- **Green button (top right):** next page. This works on current TRMNL firmware.
- **The two white buttons:** on current firmware they don't wake the display. A pending firmware change (usetrmnl/trmnl-firmware PR 612) makes them report `button_a` and `button_b`. The server already treats `button_b` as *previous page* and `button_a` as *next page*, so they start working when that firmware ships.
- After a press, the display goes back to page 1 after the time set under **Pages** (default 10 minutes). Set it to 0 to stay put.
- *Also flip to the next page on every refresh* turns the pages into a slideshow.

## Version

The current version is shown at the bottom of the settings page and at `/healthz`. It's set in `app/__init__.py`.

## Available panels

| Panel | Shows | Data source |
|---|---|---|
| Calendar | Agenda for the next N days | iCloud CalDAV, optional ICS links |
| Weather (first city) | Now, today's high/low, next days | Open-Meteo (free, no key) |
| Weather in all cities | One line per city | Open-Meteo |
| News headlines | Mixed headlines from your feeds | RSS |
| Countdowns | Days until each date | Settings page |
| Sunrise, sunset, moon | Sun times and moon phase | Open-Meteo + local calculation |
| Air quality and UV | US AQI and today's max UV | Open-Meteo air quality |
| On this day in history | One event, new each day | Wikipedia |
| Quote of the day | A line from your list | Settings page |
| Weather alerts | Active NWS alerts for the main city (heat, dust, flood...) | api.weather.gov (free) |
| Sports scores | Last/live score and next game per team | ESPN's public scoreboard data (free, unofficial) |
| Package tracking | Packages on the way, out for delivery, delivered | Parcel app API (Parcel Premium, ~$5/yr) |
| Commute / traffic time | Drive time with live traffic per route | TomTom Routing (free key, 20,000 routes/month) |
| Trivia | A question; answer shows with the next one | Open Trivia Database (free) |
| Shopping / to-do list | Unchecked items, two columns when wide | Home Assistant to-do list (e.g. Alexa) |

## Adding a panel

Create `app/panels/<name>.py`:

```python
from ..canvas import font
from .base import Panel, register

@register
class Hello(Panel):
    name = "hello"
    label = "Hello world"      # shown in the layout picker
    default_ttl = 3600         # seconds between fetches

    def fetch(self):           # runs in the background; network calls go here
        return {"msg": "Hello!"}

    def draw(self, cv, box, data):   # no network here
        x, y, w, h = box
        y = cv.title(box, "Hello")
        cv.text((x, y), data["msg"], font(20, "bold"))
```

Rebuild the container and it appears in the layout picker. Settings for your panel can go in `app/settings.py` (`DEFAULTS`) and are available as `self.s`.

## Running locally

```bash
pip install -r requirements.txt
DATA_DIR=./data uvicorn app.main:app --port 8080 --reload
```

## Notes

- All settings, including the iCloud app-specific password, are stored in `data/settings.json` on the NAS. Keep that folder out of git (it's in `.gitignore`).
- The image filename changes only when the picture changes, so the display skips redrawing when nothing is new.
- If a data source is down, the panel keeps showing the last good data; if it never loaded, the panel says so and the settings page shows the error.
