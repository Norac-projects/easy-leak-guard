# Easy Leak Guard

**Your VPN fails silently. This catches it before anyone else does.**

You set up a VPN once, saw the green checkmark, and never thought about it again. But VPNs drop. They reconnect to a different server. They leak DNS to your ISP. They tunnel IPv4 while your real IPv6 address walks straight out the front door. Sites like dnsleaktest.com give you a single snapshot — great for the two seconds you're looking at it, useless for the other 86,398 seconds of the day.

Easy Leak Guard doesn't just watch — it changes the rules of the game. The moment you arm it, your firewall is rewritten so that traffic can *only* leave through your VPN tunnel. If the tunnel dies, there is no leak window to race against: the packets that would have leaked were already blocked before the tunnel went down. And if your exit IP changes to the wrong one — a silent server switch, a hijacked route — it escalates to a full lockdown within a couple of seconds and holds it until your real IP is back.

No account. No cloud. No telemetry. Everything it knows stays in a file on your machine.

---

## Why you'll want it

- **A status you can read from across the room.** One giant indicator: green means protected, red means blocked, yellow means reconnecting. No squinting at logs.
- **Zero-second leak windows, by construction.** While armed, the OS firewall permanently allows outbound traffic only through your tunnel (plus your whitelist). A tunnel drop leaks *nothing* — not for a second, not for a millisecond — because the drop rule was already in place. This is how serious VPN kill-switches work, and it means protection never depends on how fast a poll loop notices something.
- **Two-stage response.** Guard stage: tunnel-only traffic, always on while armed. If the exit IP flowing *through* the tunnel stops matching your baseline, it escalates to full lockdown — and lifts it automatically the moment your expected IP returns. Reconnected under a different interface name? Doesn't matter; recovery is keyed on your exit IP, not on interface names.
- **It survives you closing the app.** If a leak triggers the block and the app gets closed or killed, the block *stays*. Fail-closed, the way a kill-switch should be. Reopen the app and it picks up right where it left off.
- **It finds your tunnel automatically.** No hunting for interface names. It watches whichever interface is actually carrying your internet traffic — normally the VPN — no matter what it's called. Prefer to pin it by hand? You can.
- **Honest history.** Every leak, drop, and block is logged with exact start/end times and durations, so you can finally see the pattern ("oh, it leaks every time the laptop wakes from sleep"). Plus a plain-English uptime stat and one-click report export.
- **One binary, no installs.** Package it into a single `.exe` with PyInstaller and hand it to anyone.

---

## One app, both platforms

Easy Leak Guard detects whether it's on **Windows or Linux** at launch and routes everything — firewall rules, interface discovery, privilege checks — through the right backend automatically. You never pick a platform, and there's no separate build to download.

| | Windows | Linux |
|---|---|---|
| Kill-switch engine | Windows Firewall (NetSecurity) | nftables |
| Needs elevation for the kill-switch | Administrator | root / sudo |
| Single-file binary | ✅ `.exe` via PyInstaller | Run from source or bundle per your distro |

Monitoring works without elevation on both — you'll just see a clear banner telling you the kill-switch is asleep until you relaunch with permissions. It never fails silently.

---

## What it actually checks, every few seconds

- **Exit IP** — your real public address, compared against the one you armed with. Catches silent tunnel drops and server switches.
- **DNS path** — two layers. While armed, DNS packets physically cannot leave except through the tunnel or your whitelist (port 53 is sealed everywhere else, on both platforms). On top of that there's an optional verification check: enter your VPN's DNS IP and it confirms your system is genuinely configured to use it. That check is off by default because many VPNs rotate resolver IPs — best practice is in the app and the guide below.
- **IPv6** — the guard rules cover IPv6 too, so an IPv4-only tunnel can't be bypassed by a live IPv6 route while armed; any observed IPv6 egress is also shown in the UI.
- **Local IP exposure** — enumerates what's visible on the host.
- **Tunnel state** — detects the instant your internet-facing interface changes or drops, and logs how long the gap really was.

---

## Get it running

You've got two paths. If words like "terminal" make you sweat, skip straight to **[the Potato-Proof Guide](POTATO-PROOF-GUIDE.md)** — it's written for exactly that.

For everyone else:

```bash
git clone https://github.com/Norac-projects/easy-leak-guard.git
cd easy-leak-guard
pip install -r requirements.txt
```

Then run it **with elevation** so the kill-switch can actually do its job:

```bash
# Linux
sudo python main.py

# Windows (from an Administrator terminal)
python main.py
```

Arm it once (big button on the Status tab), and you're protected.

### Build the standalone .exe (Windows)

```bash
pip install pyinstaller
pyinstaller EasyLeakGuard.spec
```

Your single binary lands in `dist/EasyLeakGuard.exe`. It requests Administrator on launch and needs nothing else installed.

---

## How the kill-switch stays out of your way

Armed doesn't mean annoying. The guard rules keep normal life working:

- Everything through the tunnel flows freely
- Your local network (printers, NAS) stays reachable — toggleable in Settings
- Loopback and DHCP work
- Cloudflare's `1.1.1.1` / `1.0.0.1` stay reachable so the app can verify your real IP even mid-lockdown
- Any IPs you whitelist in Settings — put your **VPN server address** here so the client can reconnect while everything else is sealed (DNS also opens up during a lockdown so the client can resolve its server)

During a lockdown, the moment your real exit IP matches your baseline again, the lockdown relaxes back to guard by itself — even if your tunnel came back under a different interface name. Switched servers on purpose? **Re-arm** sets the new baseline, or **Clear block** accepts the current connection as the new normal.

---

## Languages in this repo

GitHub reports this project as **~100% Python** (about 2,100 lines across ~30 files, tests included). Under the hood it also drives small amounts of **PowerShell** (Windows firewall, routing, and DNS queries) and **nftables** rule syntax on Linux — but those live inside the Python files as strings, so GitHub's language detector counts them as Python. No separate build steps, no other toolchains.

---

## Credits & licenses

Easy Leak Guard is MIT licensed (see [LICENSE](LICENSE)). It stands on:

- **[PySide6](https://doc.qt.io/qtforpython/)** — the desktop UI (Qt for Python), LGPL v3 / commercial. Used as a normal dynamically-linked dependency.
- **[psutil](https://github.com/giampaolo/psutil)** — network interface and address enumeration, BSD-3-Clause.
- **Python standard library** — `sqlite3`, `urllib`, `ctypes`, `socket`, and friends, PSF license.
- **[PyInstaller](https://pyinstaller.org/)** — packaging, GPL with a bootloader exception that permits shipping proprietary/MIT apps.
- **[nftables](https://netfilter.org/projects/nftables/)** (Linux) and **Windows Firewall / NetSecurity cmdlets** — system tools the app calls out to; not bundled.
- **[Cloudflare 1.1.1.1](https://one.one.one.one/)**, **[ipify](https://www.ipify.org/)**, **[icanhazip](https://icanhazip.com/)** — public IP-echo endpoints used for exit-IP checks.

A note on PySide6/Qt: it's LGPL, so distributing a PyInstaller bundle is fine as long as the Qt libraries remain replaceable (the default onefile bundle keeps them as separate shared libraries — you're good). This isn't legal advice; if you're shipping commercially, read the LGPL terms yourself.

---

## A word on responsibility

This is a safety net, not a guarantee. It reduces leak windows dramatically, but no tool can promise perfect anonymity. Use it to catch the failures you'd otherwise never see — and keep your own head switched on.

Built by **Norac Projects**. Found a bug or have an idea? Open an issue — they get read.
