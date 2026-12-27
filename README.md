# OpenClaw Kitchen

A self-hosted weekly dinner planner with a cookbook, portion tracking and a shared shopping list. Use the browser on its own or give a trusted local OpenClaw agent the optional Kitchen skill. Independent project, not an official OpenClaw integration.

<p align="center"><img src="docs/demo.gif" width="320" alt="OpenClaw Kitchen tour: Today, Week, Kitchen, Cookbook, Shop and Settings with sample data"></p>

[Security](SECURITY.md) · [Contribute](CONTRIBUTING.md) · [Changes](CHANGELOG.md)

<details><summary>View still screenshots</summary>

<img src="docs/today.png" width="225" alt="Tonight's dinner"> <img src="docs/week.png" width="225" alt="Weekly planner"> <img src="docs/stock.png" width="225" alt="Stock by quantity and date">

</details>

## Try sample data

From the repository root with Docker Compose, on a trusted local computer:

    DEMO=1 DATA_VOLUME=demo KITCHEN_PORT=5198 docker compose -p openclaw-kitchen-demo up -d --build kitchen
    docker compose -p openclaw-kitchen-demo exec kitchen cat private/password

Open http://127.0.0.1:5198 as **kitchen** with the generated password. Keep it private. The demo uses a separate Compose project, loopback port and data volume, and does not start Grocy. If port 5198 is in use, choose another free port and use it in both the start command and browser URL. Use a project name that is not already in use by a real stack, and keep that name the same in all three commands.

Try searching for 1234567890128, swapping two meals, or saving a recipe. To stop only the demo:

    docker compose -p openclaw-kitchen-demo down

Close the browser session before changing credentials.

## Start a real kitchen

    docker compose up -d --build
    docker compose exec kitchen cat private/password

1. Open http://127.0.0.1:9284 for Grocy. On a fresh standard install sign in with admin / admin and **immediately change the password**. Create an API key under Manage API keys and add products, locations and barcodes in Grocy. Use integer pack counts.
2. Sign in at http://127.0.0.1:5197. Under Settings paste the key, set your name, IANA zone, dinner window, exclusions and appliances. Preferences inform the skill, not a food-safety or allergen filter. Without a key the planner still works.
3. In Kitchen, show empty products, set units per pack before opening a pack, then add stock with its date. A 500 g pack minus 125 g leaves 375 g. Grocy counts opened packs until empty; Kitchen tracks the difference. Keep pack sizes consistent. Do not adjust the same stock in two places.
4. Week → Next plans ahead. Arrows swap neighbouring dinners. Save named recipes in Cookbook, then assign them to days. The timer is local to the tab. Record cooking once per batch; track leftover portions separately. A meal log does not consume ingredients again.

### Receipts and barcodes

Import UTF-8 CSV (no header) from an order export or transcribed receipt, **not** a receipt photo. Supply a stable unique order reference. Map names or barcodes to existing Grocy products. Each row is product, whole packs, location ID, ISO expiry. Example:

    Pasta,1,1,2028-01-01

Review before confirming. Reusing an order reference is rejected. If a write is interrupted, stop and compare the pending entry in balances.json against Grocy's journal before recovery. Do not retry blindly. Search supports keyboard scanners, typed barcodes and camera scans on browsers supporting BarcodeDetector and camera permission.

## Let OpenClaw help

On the same host with Python 3 and a trusted local agent using the default workspace:

    mkdir -p ~/.openclaw/workspace/skills ~/.config/kitchen
    cp -Rn skills/kitchen ~/.openclaw/workspace/skills/
    (umask 077; docker compose exec -T kitchen cat private/password > ~/.config/kitchen/password)
    chmod 600 ~/.config/kitchen/password

Start a new session. Sandboxed or remote agents need deliberately configured access; never publish the ports. For a different port set KITCHEN_PORT consistently in Compose and the agent environment. See [skill contract](skills/kitchen/SKILL.md) and [optional VeSync setup](integrations/vesync/README.md).

Example conversations (illustrative):

> What can I use up without touching tomorrow's dinner?<br>
> The tomatoes are due first. Are the sausages in the freezer separate from tomorrow's pack?

> I used 125 g of pasta and saved two portions.<br>
> From a 500 g pack, that leaves 375 g. Two cooked portions saved.

## Architecture

```mermaid
flowchart LR
  Browser -->|local sign-in| Kitchen
  OpenClaw --> Skill[Kitchen skill] -->|snapshot and confirmed forms| Kitchen
  Kitchen --> Plans[Private JSON and SQLite]
  Kitchen -->|API key| Grocy
  OpenClaw --> Optional[Optional fryer skill] --> VeSync
  VeSync --> Ready[Ready only: physical Start required]
```

Kitchen is a single-process Flask/Waitress app. Back up the data and grocy volumes together. Never use down -v on valued data. Demo stock is simplified and not a replica of Grocy lots. Run python alerts.py in the Kitchen container to print reminders due in the last five minutes; scheduling and delivery are separate.

## Licence

[MIT](LICENSE) for original code and documentation. Dependencies and container images retain their own licences. Screenshots show sample data.

### Optional sign-in
Sign in once, then choose Settings → Sign-in. Password protection is on by default. Only disable it on a trusted private network: everyone with access can read and edit the kitchen. Re-enabling uses the original password.
