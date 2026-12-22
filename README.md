# ⚽ Ragdoll Soccer Trickshot Binder

A small desktop app for **Ragdoll Soccer** that lets you trigger trickshot input sequences with a mouse button or keyboard key. Configure each action in the GUI, then use it while playing.

## ✨ Features

- 🎮 **Two built-in combos**
  - **Ruletka:** `Z` → `X` → `C`
  - **Rainbow:** `X` → `X`
- 🖱️ **Flexible triggers** — assign a different mouse button or keyboard key to each combo.
- 🟢 **Quick on/off control** — use the **RUN/STOP** button or press **F8**.
- 🎨 **PySide6 interface** with a loading screen and custom app icon.
- ⚙️ **Editable settings** — adjust the version and key timing in `main.py`.

## 📋 Requirements

- Python 3.10 or newer
- Windows
- Roblox with Ragdoll Soccer

## 🚀 Installation

Open PowerShell in the project folder and install the dependencies:

```powershell
py -m pip install -r requirements.txt
```

Start the app:

```powershell
py main.py
```

## 🕹️ How to use

1. Choose whether each combo is triggered by a **mouse button** or a **keyboard key**.
2. Select a mouse button or click **“Naciśnij, aby ustawić klawisz”** and press the key you want.
3. Give each combo a different trigger.
4. Click **RUN** to enable the binder. The button changes to **STOP** while it is active.
5. Press **F8** at any time after starting to toggle the binder on or off.
6. Press **F9** to close the app.

Mouse button options:

| Option | Button |
| --- | --- |
| 1 | Left |
| 2 | Right |
| 3 | Middle |
| 4 | Side button X1 |
| 5 | Side button X2 |

## 🛠️ Customization

Near the top of `main.py`, you can edit:

```python
APP_VERSION = "1.0.0"
DELAY_BETWEEN_KEYS = 0.05
```

`APP_VERSION` changes the version shown in the app. `DELAY_BETWEEN_KEYS` controls the pause between presses in a combo, in seconds.

## ⚠️ Note

Use automation responsibly and follow Roblox's and the game's rules.
