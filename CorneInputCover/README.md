# Framework Laptop 12 Corne 42 Input Cover — Rev A

This directory is a feasibility and prototype package for putting a Corne-derived
`3x6+3` (42-key) layout into the Framework Laptop 12 Input Cover. It intentionally
reuses a Framework donor cover, keycaps, scissor mechanisms, rubber domes,
touchpad, magnets, pogo interface, and controller. Only the keyboard carrier and
membrane/flex are replaced.

## What is complete in Rev A

- A 42-key layout fitted to the keyboard bay measured from
  `../Framework Laptop 12 CAD.stp`.
- A 0.50 mm carrier concept with 42 mechanism-reservation apertures, exported as
  SVG, DXF, STEP, and STL.
- A two-layer flex/membrane concept, 7-by-6 matrix allocation, provisional donor
  connector allocation, BOM, and fabrication notes.
- A current-style ZMK physical layout, matrix transform, and three-layer keymap.

Run `make` to regenerate the derived files and `make check` to validate the fit,
matrix, generated files, and ZMK binding counts. Python 3.10+ is sufficient for
the 2D files. STEP/STL export additionally needs CadQuery; see
`mechanical/requirements.txt`.

## Fixed geometry

The input-cover keyboard bay is `268.540 x 105.800 mm`, at chassis coordinates
`X=-134.270..134.270` and `Z=14.740..120.540 mm`. Rev A uses:

- 19.00 mm Framework key pitch;
- 15.76 mm preliminary donor-keycap envelope;
- 16.60 mm square mechanism reservation per key;
- 1 degree inward splay per half;
- 6.00 mm minimum center web between mechanism reservations; and
- 0.50 mm preliminary stainless carrier thickness.

The rotated reservation envelope is `265.041 x 84.543 mm`, leaving about
`1.750 mm` at each side and `10.628 mm` at the front and rear of the CAD bay.
This is a fit result, not tolerance approval: the donor scissor-hook geometry and
formed carrier datums must be measured from a sacrificial Input Cover before a
production order.

## Prototype sequence

1. Print `mechanical/fw12_corne42_layout.svg` at 100% and verify hand position and
   every cap boundary against a donor cover.
2. Disassemble one donor keyboard non-destructively where possible. Measure the
   scissor hooks, dome preload, stack height, carrier material/thickness, bends,
   and every fastening datum. Replace the square reservations in the carrier
   model with those measured features.
3. Order one laser-cut flat carrier coupon and a small contact coupon before a
   full flex. Validate scissor retention, dome collapse, contact resistance, and
   key travel.
4. Bind `zmk/fw12_corne42-layouts.dtsi` to Framework's Gen2 board definition and
   replace the provisional connector map after its pinout/source is published.
5. Only then release a formed carrier and full flex prototype (suggested quantity:
   3, so one can be sectioned during failure analysis).

## Important limits

The Framework Laptop 12 Gen2 announcement confirms a ZMK-based programmable
Input Cover, but its board definition, scanner pinout, backlight interface, boot
path, and production source were not public when Rev A was made (2026-08-24).
The electrical design therefore preserves the public Gen1 28-pin signal naming
as a **provisional allocation**, not as a claim that Gen2 is pin-compatible.

This is not yet a production-release package. Do not order tooling, a formed
carrier, or assembled flex in volume from these files. The derived STEP represents
the keyboard support insert only; it does not replace the donor's PC/ABS shell,
TPU edge, touchpad structure, magnets, or pogo hardware.

## Directory map

- `mechanical/`: source specification, generator, layout, and carrier exports.
- `electrical/`: matrix/flex concept, BOM, connector allocation, and fab notes.
- `zmk/`: matrix transform, physical layout, example keymap, and integration notes.
- `scripts/validate.py`: reproducible design checks.

## Upstream references

- Framework's [Gen2 Laptop 12 announcement](https://community.frame.work/t/framework-laptop-12-now-with-core-series-3/84179)
  for the ZMK-based Input Cover statement.
- Framework's [Laptop 12 hardware repository](https://github.com/FrameworkComputer/Framework-Laptop-12)
  for the system CAD and original 28-pin keyboard interface.
- foostan's [Corne repository](https://github.com/foostan/crkbd), geometry read at
  commit `63366fb7f51cf2a796462fdd90527e99dd126055`.
- ZMK's [matrix scanning](https://zmk.dev/docs/config/kscan),
  [physical layout](https://zmk.dev/docs/hardware-integration/physical-layouts),
  and [ZMK Studio](https://zmk.dev/docs/features/studio) documentation.
