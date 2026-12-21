## 2. Rafael's settings brought over

- **Status:** Done (2026-12-20) — `windows/bring-settings.sh`; run on Rafael's settings the same day
- **Type:** code
- **Depends on:** windows-app/2 (the Windows settings folder)
- **Contract:**
  - In: the Docker writer's settings folder
    (`~/.config/mocap-writer/trelby` in WSL)
  - Requires: run once, by hand, with both writers closed; the source is
    only read. It stops if the Windows folder already has settings
  - Delivers: `windows/bring-settings.sh`: the settings, the recent files
    with `/mnt/g/…` as `G:\…`, the personal dictionary. Screen fonts are
    left at Windows' defaults, since GTK's font names mean nothing there;
    the container's `/app` start folder becomes `G:\`
  - Pending recovery copies are not converted: their names are tied to the
    path (`trelby/autosave.py:45`). If there are any, the script says so and
    stops: open them in the Docker writer first
- **Out of scope:** keeping the two folders in step afterwards
- **Tests:** a neutral settings folder converted and loaded; each stop;
  the source unchanged
