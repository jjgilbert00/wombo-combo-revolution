# Is it safe?

You shouldn't have to take our word for it. This page says what Wombo Combo does on your computer, how
to check your download is the real one, and what to do if something warns you about it.

## What it does, and doesn't

| | |
|---|---|
| **Your keyboard** | In its own window, it reads keys like any program. While another program is in front, it asks Windows only whether its own hotkeys (such as F6: they're listed in *Settings > Change keys*) are down. It can't see anything else you type. |
| **Your controller** | Read 60 times a second, including while the game is in front. That's what it's for. |
| **Your screen** | Captured only while you're recording, and only if *Record video* is on. The video stays on your computer. |
| **Your sound** | Off unless you turn on *Record game sound*. Then, while you're recording a video, it asks Windows for the sound of one program, the game in front. It never records a microphone or any other program. |
| **The internet** | Only when you use the Hub menu or click a hub link, and only the hub in Settings. Sharing sends the recording, not your attempts, and nothing is published until you press Upload in your browser. No accounts, tracking, adverts or automatic updates. |
| **Your files** | Settings and hub recordings are in `%APPDATA%\wombocombo`, logs in `%USERPROFILE%\.kivy`. Recordings go where you save them. |
| **Windows** | It never asks for administrator rights and doesn't start with Windows. Turning on *Open hub links* registers `wombocombo://` links for your account; turning it off removes that. |
| **The game** | It doesn't read or change the game or its memory. Demos press buttons on a virtual controller, and need a driver you'd install yourself. |
| **Recordings from other people** | They're data, never programs. Everything in one is checked before it's used. |

To remove it, turn off *Open hub links* if you turned it on, then delete its folder and the two above.

## Checking your download

Get it only from [this project's releases](https://github.com/jjgilbert00/wombo-combo-revolution/releases).
From version 0.2.0, each is built by GitHub's own servers from the source code here, not on anyone's
computer. The build uses an exact list of packages, each checked against its fingerprint, and stops if
Microsoft Defender finds anything.

**The quick check:** in PowerShell, in the folder you downloaded it to, this should give the same letters
and numbers as `SHA256SUMS.txt` on the release's page (capitals don't matter):

```powershell
Get-FileHash WomboCombo-windows.zip
```

**The thorough one**, with [GitHub's command line](https://cli.github.com), proves which source code and
which build it came from:

```powershell
gh attestation verify WomboCombo-windows.zip --repo jjgilbert00/wombo-combo-revolution
```

## If something warns you

**"Windows protected your PC"** isn't a virus warning. Windows shows it for any program that isn't signed
with a paid certificate or that few people have downloaded yet, and Wombo Combo isn't signed yet. Check your
download as above; then *More info > Run anyway* opens it.

**If your antivirus names a threat**, don't run it until you've checked the download. If the check passes,
it's most likely a false alarm: some scanners distrust any program made with PyInstaller, which packs
Python programs like this one, because malware has used it too. Please
[tell us](https://github.com/jjgilbert00/wombo-combo-revolution/issues) which antivirus and what it said. If
the check doesn't pass, delete the file and tell us that too.

Don't turn your antivirus off to run Wombo Combo.

## What else is in it

The download includes Python, [Kivy](https://kivy.org), SDL, OpenCV, NumPy and
[FFmpeg](https://ffmpeg.org) (which makes the videos; the GPL version 3 build from
[gyan.dev](https://www.gyan.dev/ffmpeg/builds/), whose source code is linked there). The full list, with exact
versions, is [requirements-release.txt](https://github.com/jjgilbert00/wombo-combo-revolution/blob/main/requirements-release.txt).
