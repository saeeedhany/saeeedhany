# A living profile picture strip

One thin animated strip for your GitHub profile. You choose a scene and a name in one small file, and GitHub redraws it for you every day.

![All scenes](assets/preview.png)

## Make it yours

1. Make a public copy of this repository. Name it exactly like your GitHub username, because that is what turns it into your profile.
2. Open the **Actions** tab of your copy and enable workflows if GitHub asks.
3. In `README.md`, replace both places in the link that say `saeeedhany` with your username, and change the `alt` text.
4. Edit `live.txt`, then commit. The strip appears about a minute later.

If you still see an old picture, wait five minutes and refresh. GitHub keeps images for a short while.

## Settings

Everything lives in `live.txt`:

```
gif: hole
name: Sara
date: gregorian
timezone: Europe/Berlin
```

1. `gif` is the scene to show. Pick any name from the picture above.
2. `name` is the text used by `dvd`, `eaten`, `lens`, `sand` and `smash`. Without it, your GitHub username is used.
3. `name dvd` gives one scene its own text. It works with any of those five.
4. `date` is `hijri`, `gregorian` or `off`. Without it, no date is shown.
5. `timezone` decides when a new day starts, for example `Africa/Cairo`. Without it, UTC is used.
6. `shift` moves the Hijri date by whole days, for example `1` or `-1`, to match your country.
7. `lantern: on` shows the `ramadan` scene by itself during Ramadan. Without it, nothing changes in Ramadan.

Names can be Arabic, English or both together, and long names shrink to fit. If a letter is missing from the font, or a setting is wrong, the run stops with a message in the Actions tab and your old picture stays up.

## Scenes that change by themselves

1. `moon` and `yarn` show the real phase of tonight's moon.
2. `year` is built from your last year of contributions.

The scenes `dvd`, `flock`, `horse`, `smash`, `wave` and `year` never show a date.

## Add your own

Put a gif in `assets/gifs/` and write its file name, without `.gif`, in `live.txt`. A strip of 1272 by 96 pixels with a transparent background fits best.

To draw a scene with code, write a function that takes the settings and returns a list of frames and a list of durations in milliseconds, then add it to `SCENES` in `scripts/live.py`.

To try a scene without publishing it, run the `live` workflow by hand and type its name in the preview box.

## Credits

1. Neko sprites from [oneko.js](https://github.com/adryd325/oneko.js) by adryd, MIT License, see `assets/oneko-LICENSE`.
2. Moon map by NASA's Scientific Visualization Studio.
3. The horse is from Eadweard Muybridge's photographs, public domain.
4. The wave is from Hokusai's Under the Wave off Kanagawa, public domain.
5. The peacocks are from al Jazari's water clock, 1315, The Metropolitan Museum of Art, public domain.
6. Fonts are Aref Ruqaa and 0xProto, SIL Open Font License, see `assets/fonts`.
7. The hanging figures in `alive` and `ayesh` are sprites from Doom and belong to id Software.
