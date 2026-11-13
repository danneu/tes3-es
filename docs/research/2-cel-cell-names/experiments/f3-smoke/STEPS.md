# T1 smoke test: does a `.cel` row show on every screen that names a cell?

Research 2, task T1; the result is finding F3. It tests H1 and half of H5.

## What it tests

The `.cel` file in this folder's `data` folder holds six rows (`build.py#ROWS`). Each key is a
cell name as the current build holds it, so no plugin changes. Each shown
name ends in a `[cel N]` mark that no record holds. If the mark is on
screen, the row supplied the name. If the plain name is on screen, that
screen skips the map.

| Mark | Key | Proves |
|---|---|---|
| `[cel 1]` | `Seyda Neen` | a named exterior; an accent in the value ("Neén") |
| `[cel 2]` | `Seyda Neen, Taberna de Arrille` | an interior whose key holds a comma |
| `[cel 3]` | `Addamasartus` | an interior only `Morrowind.esm` defines, which is what every cell becomes after the migration |
| `[cel 4]` | `Balmora` | a travel destination |
| `[cel 5]` | `Región de la Costa Amarga` | a region name shown for an unnamed exterior; an accent in the key |
| `[cel 6]` | `seyda neen, faro` | control: a key in the wrong case must match nothing |

## Run it

The test adds one `data=` folder to the playtest profile. It edits no
config and no build.

With the profile already in `tmp/playtest/` (no rebuild), from the repo
root. The program path is the default of `justfile`'s `OPENMW_BIN`:

    /Applications/OpenMW.app/Contents/MacOS/openmw --replace=config --config tmp/playtest \
      --data "$PWD/docs/research/2-cel-cell-names/experiments/f3-smoke/data" \
      --skip-menu --start "Seyda Neen"

Or with a fresh build of the working tree, which also builds any other
session's uncommitted edits:

    just play -- --data "$PWD/docs/research/2-cel-cell-names/experiments/f3-smoke/data" --skip-menu --start "Seyda Neen"

`--start "Seyda Neen"` is itself a check: the engine still finds the cell
by its own name.

## Screens to check

Write down what each one shows, mark included.

1. **HUD, exterior.** On arrival the cell name fades in at the bottom
   left. Expect `Seyda Neén [cel 1]`. If you miss it, enter and leave a
   building.
2. **World map.** Open the map, switch to the world view, and hover the
   Seyda Neen marker. Expect `Seyda Neén [cel 1]`.
3. **Door tooltip, going in.** Look at the door of Arrille's tavern.
   Expect `Seyda Neen, Taberna [cel 2]`.
4. **Local map, door marker.** Open the local map and hover the door
   marker on Arrille's tavern. Expect `Seyda Neen, Taberna [cel 2]`.
5. **HUD and map title, interior.** Go in. Expect `Seyda Neen, Taberna
   [cel 2]` in the fade-in and as the map window's title.
6. **Door tooltip, going out.** Look at the door back out. Expect
   `Seyda Neén [cel 1]`.
7. **Save dialog.** Save inside the tavern, then open the Load dialog and
   select the save. Expect `Seyda Neen, Taberna [cel 2]` as its place.
8. **Control.** Outside, look at the lighthouse door. Expect plain
   `Seyda Neen, Faro`, with no mark.
9. **Travel window.** Talk to the silt strider driver and choose travel.
   Expect `Balmora [cel 4]`; the other towns stay plain. Note the order
   of the list.
10. **An interior with no record of ours.** Cross the bridge by the silt
    strider and look at the door of the cave. Expect
    `Cueva Addamasartus [cel 3]`. Go in and check the HUD and map title.
11. **Region name.** Walk north out of town until the HUD shows a new
    name. Expect `Costa Amarga [cel 5]`.
12. **Console, by name.** Open the console and run each line:

        coc "Addamasartus"
        coc "Cueva Addamasartus [cel 3]"

    Expect the first to move you into the cave and the second to fail:
    the cell's own name has not changed.

## Reading the result

| What you see | Meaning |
|---|---|
| Every mark where expected, the control plain, the second `coc` fails | H1 holds on these screens |
| No mark anywhere | OpenMW did not load the file: check the `--data` path, then the name `Morrowind (es).cel` |
| Marks on some screens, plain names on others | those screens skip the map; name them in F3. This is what gate G1 asks about |
| `[cel 1]` shows but without the accent, or as a wrong letter | the value does not pass the encoder |
| No `[cel 5]`, the region name plain | the accented key does not match, or the region path skips the map |
| `NO DEBE VERSE [cel 6]` on the lighthouse door | keys are not case-sensitive, against F1 |

OpenMW logs nothing when a `.cel` file is missing
(`components/translation/translation.cpp#Storage::loadData`).

## Clean up

Nothing to restore. Delete the test save from the Load dialog. It lives
in `tmp/playtest/userdata/`, not in your own saves.
