# Battlefront III PC mods

Every mod for KadeFett's SWBF3 PC, in one list. The game's manager reads this list, so a mod listed here shows up
for every player under **Mods > Browse** and installs with one click.

- [Installing mods](#installing-mods)
- [How mods work](#how-mods-work)
- [Making a mod](#making-a-mod)
- [Pictures for your mod](#pictures-for-your-mod)
- [Sharing your mod](#sharing-your-mod)
- [Updating your mod](#updating-your-mod)
- [Rules](#rules)

## Installing mods

1. Open the manager: double-click `BattlefrontIII.exe`.
2. Go to **Mods**. **Browse** shows every released mod, plus any mod you already have (marked **Installed**).
   **Featured** puts the most downloaded first; **Recently Added** puts the newest first. Mods marked **✓ Approved** have
   been checked by the Battlefront III PC team. Click one to see its pictures and description, then **Install**.
3. Under **Installed**, tick a mod to switch it on, untick it to switch it off. Nothing is deleted when you untick.
4. Start the game. Changes take effect the next time the game starts.

Got a mod as a zip from somewhere else? **Installed > Install from file**.

If the game crashes or acts strangely, try **Switch every mod off** before reporting a bug, and say which mods you use.

## How mods work

- Each mod lives in its own folder: `Addon\<mod name>\` (for example `Addon\KadeFett's Mashup Eras\`).
- A mod holds only the files it changes, at the same paths the game uses. The game loads a mod's file instead of its own.
- `Addon\mods.ini` is the list of mods and which are on. The manager writes it; you don't need to touch it.
- When two mods change the same file, the one **higher** in the Installed list wins. Use **Up / Down** to choose.
  The manager warns you when two mods share files.
- Updates to the game never touch your mods.
- The manager checks every download against this list's SHA-256 before installing, and refuses zips that contain
  programs or scripts.

## Making a mod

A mod is a **zip** with a `mod.json` file and the game files you changed:

```
My Mod.zip
├── mod.json
├── assets/bf/tex_wi_v2/textures/...     textures (.wit)
├── assets/bf/...                        models, levels, anything else under assets
├── data/bf/...                          game data (.war, .res ...)
└── hd/0123456789abcdef.rgba             HD textures (named by their hash, as in the HD folder)
```

Use the same folder names and file names the game uses. `Data\PC\names.txt` in your game folder lists which PC folder
each game path is. Start from [`template/`](template/) in this repo.

`mod.json`:

```json
{
  "id": "mashup-eras",
  "name": "KadeFett's Mashup Eras",
  "version": "1.0",
  "author": "KadeFett",
  "description": "Both eras on every map. Clone Wars and Galactic Civil War units side by side.",
  "min_game_version": "0.5.4"
}
```

| Field | What it is |
|---|---|
| `id` | Short, unique, lower case, dashes instead of spaces. **Never change it** once released: it's how updates find your mod. |
| `name` | The name players see. Also the folder name in `Addon\`. |
| `version` | Raise it for every release (`1.0`, `1.1`, `2.0`). Players see "Update available" when this goes up. |
| `author` | You. |
| `description` | A few sentences on what it changes. |
| `min_game_version` | The oldest game version it works with (leave it out if any). |

Test it: zip it, then in the manager **Installed > Install from file**, start the game and play. `log.txt` lists the
mods the game loaded and how many files each one changed, lines starting `(mod1)`.

Not allowed in a zip: `.exe .dll .bat .cmd .ps1 .js .vbs .msi .lnk .reg` and other programs or scripts. The manager
refuses the whole zip.

Good to know:
- `templates.war` is fixed by the game as it loads. A mod that replaces it can stop some PC fixes working; the manager
  warns players about that.
- `levelselect.res` (the map list) is one whole file: a mod that changes it replaces the whole list, so two map mods that
  both change it can't be on together.

## Pictures for your mod

Pictures are what make people click. Send **1 to 4** of them:

- **Size:** 1920x1080 or 1280x720 (16:9). The first one is also the small card picture in Browse, cropped to 16:9.
- **Format:** `.jpg` or `.png`, under **2 MB** each.
- **What to show:** your mod in the game, in a real match. No text or logos over the picture. The first picture should
  show the biggest change at a glance.
- Take them in game with the screenshot key; they're saved in your game's `screenshots` folder.

## Sharing your mod

### Submit it here (recommended)

1. Click **[Issues > New issue > Submit a mod](../../issues/new?template=submit-mod.yml)**.
2. Fill in the name, a mod id, the version, a one-line summary and the type.
3. Drag your **zip** (up to 25 MB) and **1 to 4 pictures** into the **Files** box, and wait for the uploads to finish.
   Bigger than 25 MB? Put the zip on a GitHub release and paste its link in **Zip link** instead.
4. Click **Create**.

A bot checks your zip within a couple of minutes and replies on your submission. If something needs fixing it says
what; edit your submission (… menu > Edit) and it checks again. When the checks pass, the bot publishes it straight
away: your mod is then in every player's **Mods > Browse** tab. You don't have to wait for anyone. Later, the
Battlefront III PC team may have a look and give it the **✓ Approved** tag. You need a free GitHub account; you don't
need git or anything else.

An update to a mod someone else submitted waits for a maintainer before it's listed, so nobody can take over your mod.

### Or post it on Discord

Post in the **MOD RELEASES** channel with your zip, name, version, a one-line summary, the type and your pictures. A
maintainer submits it here for you.

## Updating your mod

Submit it again with the **same mod id** and a **higher version**. Players get **Update available** in Browse;
updating keeps their on/off choice and order.

## Rules

- Your own work, or work you have permission to share. Credit others in your description.
- No programs, scripts, or anything that touches files outside the game's Addon folder.
- Nothing that cheats in online play against people who don't have the mod.
- Mods are made by the community. Only mods marked **✓ Approved** have been checked by the PC team. Mods that break
  these rules are removed.
