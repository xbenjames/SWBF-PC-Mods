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
2. Go to **Mods**. **Browse** shows every released mod. Click one to see its pictures and description, then **Install**.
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

### The easy way: Discord

Post in the **MOD RELEASES** channel of the Discord with:

1. the mod zip (or a link to it if it's over the upload limit),
2. its name, version and a one-line summary,
3. what kind it is: `Skins`, `Maps`, `Sounds`, `Gameplay`, `UI`, `HD textures`,
4. your pictures,
5. which game version you tested it on.

A maintainer checks it, uploads it here and adds it to the list. You'll be told when it's live.

### The GitHub way: fork this repo

Everything happens on the GitHub website; you don't need git. You need a free GitHub account.

1. **Fork this repo.** Click **Fork** (top right of this page), then **Create fork**. You now have your own copy,
   `github.com/<you>/SWBF-PC-Mods`.
2. **Upload your mod zip as a release of your fork.** In your fork: **Releases** (right side) > **Draft a new release**.
   - Tag: your mod's id and version, for example `mashup-eras-1.0` (click "Create new tag").
   - Title: your mod's name and version.
   - Drag your zip into the "Attach binaries" box (up to 2 GB), then **Publish release**.
   - Right-click the zip's link on the release page > **Copy link**. That's your `download` link.
3. **Add your pictures.** On your computer, make a folder named after your mod's id (`mashup-eras`) holding your
   pictures named `1.jpg`, `2.jpg` ... In your fork, open the `images` folder, then **Add file > Upload files**, drag
   that folder in, and **Commit changes**.
4. **Add your mod to the list.** In your fork, open `index.json`, click the pencil (Edit), and add your entry inside
   the `"mods": [ ... ]` brackets (copy the [example below](#the-entry-in-indexjson); put a comma between entries).
   - `sha256`: in Windows, open PowerShell in the zip's folder and run `Get-FileHash "My Mod.zip"`; copy the Hash.
   - `size`: right-click the zip > Properties > Size, the number in bytes (not "Size on disk").
   - `screenshots`: `https://raw.githubusercontent.com/xbenjames/SWBF-PC-Mods/main/images/<your-mod-id>/1.jpg` and
     so on. Write them with **xbenjames**, not your name: they start working once your mod is merged.
   - **Commit changes**.
5. **Open a pull request.** On your fork's main page: **Contribute > Open pull request**. Say in a line what the mod is
   and which game version you tested. A maintainer checks it and merges it; then it's in every player's Browse tab.

If you have Python and the game's source, `python tools/mods/make_mod_entry.py "My Mod.zip" --download <link> ...` checks
your zip and writes the entry for you (sha256 and size included).

### The entry in index.json

```json
{
  "id": "mashup-eras",
  "name": "KadeFett's Mashup Eras",
  "author": "KadeFett",
  "version": "1.0",
  "summary": "Both eras on every map.",
  "description": "Longer text shown on the mod's page.",
  "tags": ["Gameplay", "Maps"],
  "screenshots": [
    "https://raw.githubusercontent.com/xbenjames/SWBF-PC-Mods/main/images/mashup-eras/1.jpg"
  ],
  "download": "https://github.com/YourName/SWBF-PC-Mods/releases/download/mashup-eras-1.0/Mashup.Eras.zip",
  "sha256": "the zip's SHA-256 (64 hex characters)",
  "size": 12345678,
  "min_game_version": "0.5.4",
  "released": "2026-12-12",
  "discord": "link to the Discord post, if there is one"
}
```

The `download` link is your fork's release link
(`https://github.com/<you>/SWBF-PC-Mods/releases/download/<tag>/<file>.zip`). Downloads and pictures must be `https://` links on GitHub (`github.com`, `raw.githubusercontent.com`,
`objects.githubusercontent.com`, `release-assets.githubusercontent.com`, `user-images.githubusercontent.com`). The
manager ignores entries with any other link or without a SHA-256.

## Updating your mod

Keep the same `id` and raise `version`. Make a new release on your fork with the new zip, then (in your fork, after
**Sync fork** so it has the latest list) update your entry's `version`, `download`, `sha256`, `size` and `released` in
`index.json`, and open a pull request again. Players get **Update available** in Browse; updating keeps their on/off choice and order.

## Rules

- Your own work, or work you have permission to share. Credit others in your description.
- No programs, scripts, or anything that touches files outside the game's Addon folder.
- Nothing that cheats in online play against people who don't have the mod.
- Mods are made by the community and aren't checked by the PC team. Mods that break these rules are removed.
