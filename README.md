# .github

## What this is

This repository holds the public profile of the fnyx-group organization on GitHub. GitHub shows profile/README.md on the page of the organization.

## Banner

The banner at the top of the profile is the signal field of fnyx-group.org, with the logo in the middle. scripts/banner.py draws it, with the same tiles, seed, colors and moving lights as scripts/champ.py in the website repository. It writes two files, profile/assets/banner.svg with the moving lights and profile/assets/banner-still.svg without movement, shown when reduced motion is requested.

The script needs Python 3 and nothing else. To draw the banner again, run the command below from the root of the repository.

```
python3 scripts/banner.py
```

The shapes of the logo are read from profile/assets/fnyx-group_logo_blanc.svg, so the banner holds no text and does not depend on a font.
