<div align="center">
<img src="https://capsule-render.vercel.app/api?type=transparent&text=Easy%20Leak%20Guard&fontSize=90&fontColor=38bdf8&animation=twinkling&height=140&fontAlignY=50" width="100%" alt="Easy Leak Guard" />
<br />
<b><i>A Norac Projects tool</i></b>
<br />
<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=24&pause=1000&color=F75C7E&center=true&vCenter=true&width=850&lines=Your+VPN+can+drop.+Your+traffic+shouldn't.;Firewall+protection+before+the+leak%2C+not+after." alt="Typing SVG" />
<br /><br />
<img src="src/Mainscreen.png" alt="Main Screen Easy Leak Guard" width="80%" />
<br /><br />
<p>
  <img src="https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Windows-10%2F11-00A4EF?style=for-the-badge&logo=windows&logoColor=white" />
  <img src="https://img.shields.io/badge/Linux-Compatible-FCC624?style=for-the-badge&logo=linux&logoColor=black" />
  <img src="https://img.shields.io/badge/License-MIT-2ea44f?style=for-the-badge&logo=opensourceinitiative&logoColor=white" />
</p>
<br />
</div>

Your VPN can drop without telling you. Easy Leak Guard makes sure your traffic doesn't quietly fall back to your normal connection.

A VPN kill-switch is only useful if it blocks traffic before a leak can happen. Easy Leak Guard applies firewall rules while protection is armed, so outbound traffic is restricted to your VPN tunnel and the connections you explicitly allow. If the public exit IP changes unexpectedly, it steps up to a full lockdown and keeps it there until your expected IP comes back.

No account. No cloud. No telemetry. Your protection state and history stay on your machine.

---

## 💡 Why this exists

You connect to a VPN, see the reassuring green indicator, and get on with your day. Then the laptop wakes from sleep, Wi-Fi changes, the VPN reconnects to another server, or the tunnel drops for a moment.

The problem is that a normal connection can come back before you notice anything is wrong. Your browser keeps working, your downloads continue, and your real IP may already be out in the open.

A website that checks your IP once can only tell you what happened during that one test. It can't watch the other hours of the day.

Easy Leak Guard takes a different approach: don't wait for a leak to be detected before blocking traffic. Put the firewall rules in place first, then monitor the connection and escalate to a stricter lockdown when the exit IP stops matching your baseline.

---

## 🎯 What it does

Easy Leak Guard is more than an IP checker. It combines firewall enforcement with continuous connection monitoring:

| 🛡️ Feature | 🗣️ What it means for you |
| --- | --- |
| 🚧 **Pre-applied kill-switch** | While armed, outbound traffic is restricted to your VPN tunnel and your configured exceptions. If the tunnel drops, traffic cannot simply fall back to your regular interface. |
| 🔒 **Two-stage protection** | The normal Guard stage keeps traffic on the tunnel. If the exit IP no longer matches the baseline you armed with, Easy Leak Guard escalates to a full lockdown. |
| 🔄 **Automatic recovery** | When your expected exit IP returns, the lockdown relaxes automatically. Recovery is based on the public exit IP, not the VPN interface name, so reconnecting under a different interface name is fine. |
| 🔍 **Automatic tunnel discovery** | It identifies the interface carrying your internet traffic. You don't need to guess whether your VPN is called `tun0`, `wg0`, or something else — and you can pin an interface manually when you prefer. |
| 🌐 **Exit IP monitoring** | Checks the public IP seen through the connection and compares it with the baseline captured when you armed protection. This helps catch silent disconnects and unexpected server changes. |
| 🧅 **DNS leak protection** | Firewall rules prevent DNS traffic on port 53 from escaping outside the tunnel or your whitelist. An optional resolver check can also verify that your system is using the DNS IP you expect. |
| 🧬 **IPv6 coverage** | The guard rules cover IPv6 as well as IPv4, so an IPv6 route can't quietly bypass an IPv4-only VPN tunnel while protection is armed. |
| 🧾 **Useful history** | Leaks, tunnel drops, and blocks are recorded with start/end times and durations. You also get uptime information and a one-click report export. |
| 🚦 **Readable status** | One clear status indicator tells you whether you're protected, blocked, or reconnecting. No need to decode a wall of firewall logs. |
| 💥 **Fail-closed behaviour** | If a lockdown is triggered and you close or kill the app, the firewall block stays in place. Reopen the app and it can resume from the existing protection state. |

---

## 🖥️ Windows and Linux

One application, two firewall backends. Easy Leak Guard detects the operating system and uses the appropriate firewall and interface-discovery logic automatically.

| | **Windows** | **Linux** |
| --- | --- | --- |
| Firewall backend | Windows Firewall (NetSecurity) | `nftables` |
| Permission needed to enforce protection | Administrator | `root` / `sudo` |
| Run from source | Yes | Yes |
| Standalone build | Single `.exe` with PyInstaller | Run from source or package for your distribution |

Monitoring can run without elevation on either platform, but the kill-switch cannot enforce firewall rules without the required permissions. The app makes that state visible rather than pretending you're protected.

macOS is not currently supported.

---

## 🚀 Quick start

### Requirements

- Python **3.13**
- Windows or Linux
- Administrator/root permissions to enable the kill-switch
- An active VPN connection to protect

Clone the repository and install the dependencies:

```bash
git clone https://github.com/Norac-projects/easy-leak-guard.git
cd easy-leak-guard
pip install -r requirements.txt
```

### Run on Linux

```bash
sudo python main.py
```

### Run on Windows

Open **Command Prompt** or **PowerShell as Administrator**, navigate to the project folder, and run:

```powershell
python main.py
```

Once the app opens, go to the **Status** tab and press the main button to arm protection. The app captures your current VPN exit IP as the baseline and applies the firewall rules.

🥔 **New to terminals or Python?** Follow the [Potato-Proof Guide](POTATO-PROOF-GUIDE.md). It walks through downloading, installing, and launching the app one step at a time.

---

## 📦 Build a standalone Windows executable

Want to run Easy Leak Guard without installing Python on the target machine? Build the single-file Windows executable with PyInstaller:

```bash
pip install pyinstaller
pyinstaller EasyLeakGuard.spec
```

Your executable will be created here:

```text
dist/EasyLeakGuard.exe
```

The build requests Administrator privileges when launched, because the kill-switch needs permission to manage Windows Firewall rules.

---

## ⚙️ What stays reachable while protection is armed?

A kill-switch shouldn't make your computer unusable. Easy Leak Guard keeps the essential connections working while restricting the traffic that could expose your real connection:

- Traffic through the VPN tunnel is allowed.
- Loopback and DHCP continue to work.
- Local network access (for printers, NAS devices, and similar equipment) can be enabled or disabled in Settings.
- Cloudflare's `1.1.1.1` and `1.0.0.1` remain reachable so the app can verify your public IP, including during a lockdown.
- You can whitelist the IP addresses needed by your VPN client — for example, its server address — so it can reconnect while other traffic is blocked. DNS access for whitelisted destinations is handled as part of that recovery path.

During a full lockdown, the app keeps checking for your expected exit IP. When it returns, protection automatically steps back to the normal Guard stage. Changed VPN servers on purpose? Re-arm to capture the new baseline, or use **Clear block** to accept the current connection as the new normal.

---

## 🔎 What it checks

| Check | What it looks for |
| --- | --- |
| Public exit IP | Whether the address visible to the internet still matches your armed baseline. |
| DNS path | Whether DNS traffic is restricted to the VPN tunnel or an allowed destination, with an optional check against your expected VPN resolver. |
| IPv6 | Whether IPv6 is covered by the active guard rules and whether IPv6 egress is visible. |
| Local addresses | Which local IP addresses are visible on the machine. |
| Tunnel state | Whether the internet-facing interface changes or drops, including how long the interruption lasts. |

The DNS resolver verification is optional and disabled by default. Some VPN providers rotate resolver addresses, so enable it only when you know the DNS IP you expect to use.

---

## 🧱 Built with

| Component | Used for | License |
| --- | --- | --- |
| [Python](https://www.python.org/) | Application logic and system integration | PSF License |
| [PySide6](https://doc.qt.io/qtforpython/) | Desktop interface | LGPL-3.0 |
| [psutil](https://github.com/giampaolo/psutil) | Network interface and address enumeration | BSD-3-Clause |
| [PyInstaller](https://pyinstaller.org/) | Building the standalone Windows executable | GPL-2.0 with bootloader exception |
| Windows Firewall / NetSecurity | Windows firewall enforcement | Windows system component |
| [nftables](https://netfilter.org/projects/nftables/) | Linux firewall enforcement | Linux system component |

The app also uses Python's standard library for tasks such as networking, local state, and system integration. PyInstaller is a build tool, not a runtime service.

---

## 📬 Reach Me

| Platform | Handle |
| --- | --- |
| ✉️ Email | [Norac-Projects@Proton.me](mailto:Norac-Projects@Proton.me) |
| ✈️ Telegram | [@NoracProjects](https://t.me/NoracProjects) |
| 📷 Instagram | [@NoracProjects](https://www.instagram.com/NoracProjects/) |
| 🟠 Reddit | [u/Norac-Projects](https://www.reddit.com/user/Norac-Projects/) |

---

## 🤝 Let's Collaborate

Found a bug, a VPN edge case, or a firewall behaviour that should be handled better? Open an issue. Reports that include your operating system, VPN type, and the steps that reproduce the problem are especially useful.

I'm also happy to hear ideas around desktop tooling, networking, privacy-first software, and security-conscious system utilities. If you have an improvement in mind, open an issue or get in touch.

---

## ☕ Support the Work

If Easy Leak Guard saved you from a leak — or just gave you some peace of mind — you're welcome to support the work. Entirely optional, always appreciated, never expected.

₿ **Bitcoin (BTC):** `1Ka1cNmfhbNej9iiLzvfVzYqEZh2e1vbNk`

---

## 📜 License

MIT — see [LICENSE](LICENSE). Use it, fork it, ship it.

Part of **Norac Projects**.

*Built because a VPN connection shouldn't be trusted just because its icon is green.*
