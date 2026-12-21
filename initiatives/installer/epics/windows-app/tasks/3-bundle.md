## 3. The bundled program

- **Status:** Done (2026-12-20) — `windows/build.sh`; checked by `check.exe`, 226 MB
- **Type:** build script
- **Depends on:** 2
- **Contract:**
  - In: a clean commit; the Windows Python of task 1
  - Requires: a clean working tree with its submodule in place, else it
    stops; PyInstaller pinned in the Windows lockfile; a folder bundle, not
    a single file, which unpacks itself on each start
  - Delivers: `windows/build.sh` → `mocap-writer\` with `mocap-writer.exe`,
    its icon, the resources, dictionaries, manual and `mocap_contracts`; a
    `version.txt` with the version and the commit, shown in About
    (`trelby/misc.py:21` stays upstream's version); `LICENSE` and the
    libraries' licences; a log file for errors, since there is no console
  - `misc.getFullPath` and every file read by path work from the bundle
- **Out of scope:** the installer; signing
- **Tests:** the epic gate
