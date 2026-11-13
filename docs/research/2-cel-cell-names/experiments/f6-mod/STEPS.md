# T4 mod test: an English plugin loaded after ours

Research 2, task T4; the result is finding F6. It tests H2 and the second
half of H5.

## What it tests

The test plugin in this folder's `data` folder stands in for an untranslated mod
(`build.py`). It loads last and holds two cells under their English names:

- the interior `Addamasartus`, with a crate and a lantern added just
  inside the door;
- the exterior `Ahemmusa Camp`. Core's own record names that cell
  `Campamento Ahemmusa`. The test plugin wins, so the cell's own name is
  English again, as it would be under any mod that edits the cell.

The `.cel` file beside it maps both English names to marked Spanish ones.

## Run it

Quit OpenMW first. From the repo root, as one line:

    /Applications/OpenMW.app/Contents/MacOS/openmw --replace=config --config tmp/playtest --data "$PWD/docs/research/2-cel-cell-names/experiments/f6-mod/data" --content cel-test-english-mod.esp --skip-menu --start "Seyda Neen"

## Checks

1. Open the console and run `coc "Addamasartus"`. Expect to land in the
   cave, with `Cueva Addamasartus [cel 3]` at the bottom left, and one
   crate with one lit lantern over it a step ahead. The cave's own
   contents are there once, not twice: walk in a little and look for
   doubled creatures or crates.
2. Run `coc "Ahemmusa Camp"`. Expect to land among the yurts with
   `Campamento Ahemmusa [cel 7]` at the bottom left.
3. Open the world map and hover the camp's marker. Expect
   `Campamento Ahemmusa [cel 7]`.
4. Run `coc "Campamento Ahemmusa"`. Expect it to fail: the test plugin's
   English name is the cell's own name now.

## Reading the result

| What you see | Meaning |
|---|---|
| The crate and lantern once, the cave's contents once, both marks | H2 and H5 hold |
| No crate | the plugin did not load, or the crate sits inside rock: say which name the HUD shows and whether check 2 works |
| Check 2 fails and check 4 works | the plugin did not load, or loaded before core |
| Plain `Ahemmusa Camp` in check 2 or 3 | the row did not match the overridden name |
| Anything doubled in the cave | an added reference does not merge as expected |
