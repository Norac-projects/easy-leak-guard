# The Potato-Proof Guide™

### *so simple a potato could do it — a Norac Projects signature*

Hi. No jargon here. If you can copy, paste, and press Enter, you can run this. We'll go one potato at a time. 🥔

---

## Potato 0: What you're about to do

You're going to run a little app that babysits your VPN and pulls the plug on your internet the *instant* your VPN springs a leak. That's the whole point. Let's get it running.

---

## Potato 1: Get Python (the engine)

This app runs on Python 3.13. You probably don't have it yet, and that's fine.

- **Windows:** Go to [python.org/downloads](https://www.python.org/downloads/), download Python 3.13, run the installer, and — this is the important bit — **tick the box that says "Add Python to PATH"** at the bottom of the first screen. Then click Install.
- **Linux:** You very likely already have it. Open a terminal and type `python3 --version`. If it says 3.13-something, you're set. If not, install it with your distro's package manager (e.g. `sudo apt install python3`).

To check it worked, open a terminal (**Windows:** press the Start key, type `cmd`, hit Enter) and type:

```
python --version
```

If a version number shows up, congratulations, you have an engine.

---

## Potato 2: Get the app onto your computer

Two ways. Pick one.

**The easy way:** On the project's GitHub page, click the green **Code** button → **Download ZIP**. Unzip it somewhere you'll remember, like your Desktop.

**The cool way** (if you have git):

```
git clone https://github.com/Norac-projects/easy-leak-guard.git
```

---

## Potato 3: Point your terminal at the app

In your terminal, you need to "walk into" the folder you just unzipped. Type `cd ` (with a space), then drag the app folder onto the terminal window and press Enter. It'll fill in the path for you.

You should now be "inside" the `easy-leak-guard` folder. You'll know because the folder name shows up in your terminal line.

---

## Potato 4: Install the app's ingredients

The app needs two small helper libraries. Grab them with one line:

```
pip install -r requirements.txt
```

Watch it download for a few seconds. When it stops and gives you your cursor back, you're done.

---

## Potato 5: Run it (the part that matters)

Here's the one rule: **the app needs "admin" powers to flip your firewall.** Without them it can still watch and warn, but it can't actually block traffic. So we launch it the strong way.

**On Windows:**
1. Close your normal terminal.
2. Press Start, type `cmd`, then **right-click** "Command Prompt" and choose **Run as administrator**.
3. Walk back into the folder (Potato 3 again), then type:
   ```
   python main.py
   ```

**On Linux:**
```
sudo python main.py
```

The window opens. If you see a red banner about permissions, you skipped the admin part — go back and do Potato 5 properly.

---

## Potato 6: Arm it

1. Make sure your VPN is connected and happy.
2. In the app, hit the big **Arm** button.
3. It reads your current VPN exit IP and remembers it as "this is correct."

That's it. The giant circle goes **green**. You're protected. Now if your VPN so much as hiccups, the circle goes **red**, your internet locks down, and you get a notification — all in about a second.

Leave it running in the background and forget about it. That's the dream.

---

## Potato 7: The one setting worth touching

Go to the **Settings** tab and find **"Allowed IPs while blocked."** Put your **VPN server's address** in there (your VPN provider lists it, or it's in your config file). This lets your VPN reconnect *through* the lockdown so everything heals itself. Hit **Save**. Done.

---

## When the potato gets confused (troubleshooting)

**"python is not recognized"** — Python isn't on your PATH. Reinstall it and tick the "Add Python to PATH" box (Potato 1).

**Red permissions banner won't go away** — You're not running as admin. Windows: right-click → Run as administrator. Linux: use `sudo`.

**I armed it and my internet died** — Once armed, only VPN-tunnel traffic is allowed, on purpose. If your VPN is connected and it's still dead, your VPN server IP probably isn't in the allowed list (Potato 7). Add it, or hit **Clear block** to accept your current connection as the new normal.

**It says my DNS is leaking but I don't think it is** — DNS detection is fussy because VPNs shuffle their DNS servers around. It's **off by default** on purpose. Best trick: set your computer's DNS to a dead address like `0.0.0.1` so nothing can resolve except through the tunnel, and leave the setting off.

**I closed the app but my internet is still blocked** — That's on purpose (fail-closed): the protection rules survive the app closing so a crash can't strip you naked. Reopen the app and hit **Disarm** to remove them.

**My VPN reconnected but the app stayed red** — Give it a couple of seconds; it re-verifies every second during a lockdown. If your VPN reconnected to a *different* server, the app is doing its job — hit **Re-arm** to accept the new server.

---

That's the whole potato. Enjoy your quietly-guarded internet. 🥔🛡️

*— Potato-Proof™, a Norac Projects signature*
