## 3. One command per version

- **Status:** Done (2026-12-20) — `windows/make-setup.sh`
- **Type:** build script
- **Depends on:** 1; `installer.md` decision 2
- **Contract:**
  - In: a commit on `dev`
  - Delivers: `windows/make-setup.sh`: the suite in Docker and on Windows,
    the bundle, the installer, its sha256, all into
    `G:\mocap-studio-downloads\apps\mocap-writer\<version>\`. It stops at
    the first failure and never writes over a version already there, so an
    earlier installer is always at hand to go back to
  - A second build on the same day is `<date>.2`
  - `README.md` says how to install, update, go back and uninstall; the
    cheat sheet says how to see the version
- **Out of scope:** automatic updates; deleting old installers
- **Tests:** a failing test stops it; an existing version is refused; then
  the initiative gate
