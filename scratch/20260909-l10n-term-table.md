# OpenMW engine l10n: contested technical terms

Input for one owner decision pass, before any `data/l10n/*/es.yaml` is written.
Nothing here is applied; the survivors become a DECISIONS entry plus a term
table for the l10n brief.

Owner ruling (2026-09-09): the neutral-LatAm target does not govern the
engine UI. UI strings take whatever is most common and familiar in Spanish
software and game menus, peninsular forms included; GUIDELINES "Variety"
continues to govern game prose in `src/` without change. The table below is
revised under that ruling, and the rows it changed are marked *(revised)*.

The "no precedent" note against "Ventana sin bordes" below was wrong: ru's
"Оконный без полей" is exactly that construction. Corrected 2026-09-09 when
the owner chose it over the literal rendering; the width numbers are in
DECISIONS 148.

Evidence: openmw `stable` / tag `openmw-0.51.0`, commit f4bec41, files
`files/data/l10n/OMWEngine/{en,de,fr,pl,ru,sv}.yaml` and
`files/data/mygui/openmw_settings_window.layout`. 456 keys across 8 contexts;
OMWEngine (177) is the one this table covers.

## What the survey actually showed

The premise of my earlier question was mostly wrong. I expected the hard part
to be "which terms does one leave in English". Across five shipped
translations, almost nothing is left in English. Only four items are kept as
loanwords by a majority:

- **HUD** -- kept by all five (de, fr, pl, ru, sv).
- **Shaders** -- kept by all five as a loanword ("Shader", "Shadery",
  "Шейдеры"); nobody uses their language's word for it.
- **VSync** -- kept by de and fr; translated by pl ("Synchronizacja pionowa")
  and ru ("Вертикальная синхронизация"); sv hybridizes ("VSynk"). The one
  genuine split.
- **Post Processing** -- kept by de and pl; translated by fr
  ("Post-traitement"), ru ("Постобработка") and sv, which does both
  ("Efterbehandling (post processing)").

Everything else (Anisotropy, Refraction, Bilinear, Groundcover, Screenshot,
Controller, Bounding Sphere Multiplier) is translated by everyone. So the
decision is not "translate or not"; it is "which Spanish word", which lands
squarely on GUIDELINES "Variety": prefer the word every dialect knows, Mexican
as tie-breaker.

## The table

Recommendation column is a proposal, not a decision. "Rejected" names the
option not taken and why, per the AGENTS.md rule for owner choices.

| en                         | Recommended                           | Rejected, and why                                                                          |
| -------------------------- | ------------------------------------- | ------------------------------------------------------------------------------------------ |
| VSync                      | Sincronización vertical               | "VSync" -- recognizable, but Spanish game UIs conventionally spell it out; pl/ru precedent |
| Adaptive                   | Adaptativo                            | "Adaptativa" -- see the agreement problem below                                            |
| Window Mode                | Modo de ventana                       | "Modo de pantalla" -- loses the distinction the combo makes                                |
| Fullscreen                 | Pantalla completa                     | "Pantalla completa exclusiva" -- not what the English says                                 |
| Windowed                   | En ventana                            | "Ventana" -- reads as a noun in a list of modes                                            |
| Windowed Fullscreen        | Ventana sin bordes *(revised 2)*      | "Pantalla completa en ventana" -- literal, but 28 chars against a 200px box, 4 past the longest upstream ships; ru ships this construction |
| Window Border              | Borde de la ventana                   | "Marco de la ventana" -- marco is the decorated frame, borde matches                       |
| Post Processing | Posprocesado *(revised)* | "Posprocesamiento" -- correct, but posprocesado is the commoner label in Spanish game menus |
| Post Processor HUD | HUD de posprocesado *(revised)* | translating HUD -- no precedent in any of the five |
| Shaders                    | Shaders                               | "Sombreadores" -- correct but nobody uses it, all five keep the loanword                   |
| Field of View              | Campo de visión                       | "Campo de vista" -- calque                                                                 |
| View Distance              | Distancia de visión                   | "Distancia de dibujado" -- jargon from other engines                                       |
| Anisotropy                 | Anisotropía                           | --                                                                                         |
| Texture Filtering          | Filtrado de texturas                  | "Filtro de texturas" -- names the thing, not the setting                                   |
| Bilinear / Trilinear       | Bilineal / Trilineal                  | "Bilinear" -- anglicism                                                                    |
| Nearest                    | Vecino más cercano                    | "Más cercano" -- ambiguous without the noun                                                |
| Gamma Correction           | Corrección de gamma                   | "Corrección gamma" -- both are used; de is the smaller change from the English             |
| Per-Pixel Lighting         | Iluminación por píxel                 | "Iluminación per-pixel" -- anglicism, cf. pl                                               |
| Lighting Method            | Método de iluminación                 | --                                                                                         |
| Clamp Lighting             | Limitar la iluminación                | "Recortar la iluminación" -- recortar suggests cropping                                    |
| Classic Falloff            | Atenuación clásica                    | "Caída clásica" -- calque                                                                  |
| Sunlight Scattering        | Dispersión de la luz solar            | "Difusión..." -- difusión is a different optical effect                                    |
| Refraction                 | Refracción                            | --                                                                                         |
| Water Shader               | Shader del agua                       | "Shader de agua" -- article reads better with a specific surface                           |
| Wobbly Shores              | Orillas ondulantes                    | "Costas temblorosas" -- these are lake and river edges too                                 |
| Groundcover                | Vegetación del suelo                  | "Cubierta vegetal" -- botanical register                                                   |
| Actors                     | Personajes                            | "Actores" -- calque; de/fr keep the calque, pl/ru do not                                   |
| Crosshair | Punto de mira *(revised)* | "Mira" -- shorter, less standard as a menu label; "retícula" -- technical register |
| Screenshot                 | Captura de pantalla                   | "Screenshot" -- only de keeps it                                                           |
| Controller | Mando *(revised)* | "Control" -- collides with the Controles tab; "Gamepad"/"Joystick" -- no precedent among the five |
| Detail Level               | Nivel de detalle                      | already a GMST; match its wording, drop the Title Case                                     |
| Menu Transparency          | Transparencia de los menús            | --                                                                                         |
| Bounding Sphere Multiplier | Multiplicador de la esfera envolvente | "esfera delimitadora" -- envolvente is the standard geometry term                          |

## Open questions for the owner

**1. Gender agreement across l10n contexts.** The VSync combo box takes its
first two items from a _different_ context: `Interface:On` / `Interface:Off`,
which the screenshot renders "Activo" / "Inactivo" (masculine). Its third item
is `OMWEngine:VSyncAdaptive`. If the label becomes "Sincronización vertical"
the natural agreement is feminine ("Adaptativa"), but it would then sit in a
list beside "Activo"/"Inactivo", which are shared by every toggle in the menu
and cannot be made feminine for this one. Recommendation: masculine
"Adaptativo" throughout, agreeing with the shared pair rather than the label.
Rejected: feminine agreement, which is locally better Spanish and globally
inconsistent.

**2. Where the UI vocabulary lives.** `terms/core/collection.json` is 318
entries of in-world vocabulary (Admiral, Wolf Giver); there is no UI namespace
and `just term` will not find any of the above. Engine UI terms are a new
kind of thing. Recommendation: a separate small table in the l10n brief, not
new entries in `terms/core` -- these are not Morrowind vocabulary and should
not compete with it in glossary lookups. Rejected: a `terms/ui` collection,
which is more machinery than 40 terms justify.

**3. "Controller" -- resolved by the ruling.** Was: neutral LatAm and the
Mexican tie-break both give "Control", which collides with the "Controles"
tab beside it, and "Mando" was excluded as peninsular. With the UI exempt,
"Mando" is simply the commonest label in Spanish game menus and the collision
disappears. Recorded here because the reasoning, not the word, is what a
future reader will need.

**4. Does the UI exemption reach the GMSTs in `src/`? -- decided: by
location (2026-09-09).** Everything in `src/` stays under GUIDELINES
"Variety"; the exemption covers only the new `data/l10n/` files. The
alternative, exempting UI strings wherever they live, was rejected: Morrowind's
GMSTs are one undifferentiated pile (menu labels, combat messages, the class
quiz) with no marker separating UI from prose, so it would have meant
inventing that category, teaching `scripts/variety.py` to skip it, and
reopening a pass DECISIONS 39 closed -- all to settle an accent mark. The
visible cost accepted: the Video tab can show a neutral GMST beside a
peninsular-tolerant YAML string. Consequence: pass 5 stays closed,
`variety.py` and `align.py` are untouched, and the "vídeo" GMSTs below are an
ordinary pass 5 escape to fix.

## Side findings, outside the l10n work

Both are in `src/` and both are pass 5 escapes that `variety-lexicon.tsv` has
no row for. The second is an error independently of dialect: DECISIONS 40
makes calques errors.

- **"vídeo" (2 GMSTs) -- actionable.**
  `src/Espanol - Morrowind/01_GameSetting.json:13158` is "Vídeo" (the tab in
  the screenshot) and :11645 is "...la tarjeta de vídeo." Peninsular; neutral
  LatAm is "video", unaccented, and there are zero unaccented occurrences in
  the file. A clean two-record fix plus a `variety-lexicon.tsv` row so the
  word cannot come back.
- **A calque in the same string.** :11645 reads "La Resolución elegida no es
  soportada por la tarjeta de vídeo." -- English passive kept ("is not
  supported"), plus a stray capital on "Resolución". Per DECISIONS 40 a calque
  is an error; "La tarjeta de video no admite la resolución elegida." is the
  restructured reading.

## Constraint settled by measurement, not a screenshot (2026-09-09)

`openmw_settings_window.layout` gives the Video tab's combo boxes a fixed
200px width (lines 283, 293) with 250px label boxes above them. The proposed
"Pantalla completa en ventana" is 28 characters; the longest string any of the
five shipped translations puts in that box is German's "Fenster in
Vollbildgröße" at 24, so it would have been 4 past upstream's own high-water
mark. The owner chose "Ventana sin bordes" (18), which ru ships as "Оконный
без полей". No screenshot needed. Recorded in DECISIONS 148.
