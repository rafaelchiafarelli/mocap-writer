## 3. Bring the 3D model

- **Type:** code
- **Depends on:** 2; blend-preview/2
- **Contract:**
  - In: a Poly Haven asset chosen in the picker
  - Requires: Use model shows the size and the resolution (1k unless
    changed) and asks before downloading; the `.blend` and the textures it
    names go into the item's `blend/` folder, in the subfolders the
    `.blend` expects, each checked against the MD5 Poly Haven gives; a path
    that would leave that folder is refused; progress and Cancel; on a
    failure or Cancel nothing is left in the item. The file is set in
    `capture.blend` (prop) or `size.blend` (set), source and note as in
    task 2; its measures are not filled in
  - Delivers: Use model, and adding a file with the files it needs to a
    bible item
- **Pre-work:** confirm with one real asset that its `.blend` finds its
  textures in those subfolders, in Blender 5.2
- **Out of scope:** converting or simplifying models; setting real
  measures from the model
- **Tests:** against recorded answers: the folder's content, a wrong MD5, a
  path with `..`, a cancel halfway. By hand: the copied `.blend` opens in
  Blender 5.2 with its textures
