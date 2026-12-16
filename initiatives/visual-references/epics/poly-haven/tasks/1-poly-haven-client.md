## 1. The Poly Haven client

- **Type:** code
- **Depends on:** Rafael's decisions 3 and 4
  (`../../../visual-references.md`); `ca-certificates` in
  `docker/Dockerfile`, which does not install it today
- **Contract:**
  - In: a search text
  - Requires: a module with no wx, standard library only. The list of
    models (`GET /assets?t=models`) is fetched once and kept on disk for a
    day under the writer's settings folder, never in the film; the search
    runs on that list, so what the creator types is not sent. Every
    request names the program in its User-Agent, as the terms require, has
    a time limit and goes only to Poly Haven's own hosts. Offline or
    refused: the kept list if there is one, else a clear message
  - Delivers: `trelby/polyhaven.py`: `search(text)`, `thumbnail(asset)`,
    `files(asset, resolution)`
- **Pre-work:** read the terms again on the day
  (https://github.com/Poly-Haven/Public-API/blob/master/ToS.md; read on
  2026-12-15: free, commercial use included; a User-Agent naming the
  program and a visible credit are required); small recorded answers of
  both endpoints in `tests/fixtures/polyhaven/`
- **Out of scope:** textures and HDRIs on their own; other sites
- **Tests:** against the recorded answers, never the network: search, an
  old list, no network, a malformed answer, a URL of another host refused
