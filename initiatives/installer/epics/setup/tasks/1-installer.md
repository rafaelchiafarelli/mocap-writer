## 1. The installer

- **Type:** build script
- **Depends on:** windows-app/3
- **Contract:**
  - In: the bundled folder and its version
  - Requires: NSIS, pinned in `docker/` (it builds Windows installers from
    Linux); installs for the current user only, with no administrator prompt
  - Delivers: `windows/installer.nsi` →
    `mocap-writer-setup-<version>.exe`: the program in
    `%LOCALAPPDATA%\Programs\mocap-writer`, Start menu and (ticked)
    desktop shortcuts, an entry with its version in Windows' installed
    apps, an uninstaller
  - Over an installed version, newer or older, it replaces the program's
    files only. With the writer open it asks to close it and never closes
    it by force
  - The uninstaller removes only what was installed, listed by name: never
    a film, a settings file or a recovery copy
  - The shortcuts have another name than the Docker one's
    `mocap-writer.lnk`, which is not replaced
- **Out of scope:** opening `.fountain` files with a double click (a task
  of its own if Rafael wants it); signing
- **Tests:** install, install over, go back, uninstall, each on Rafael's PC
  with a settings folder and a film folder compared before and after
