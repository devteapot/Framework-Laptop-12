# Flex/membrane concept

Rev A assigns the 42 switches to a diode-protected `7 row x 6 column` matrix.
This consumes seven Framework-style KSI inputs and six KSO outputs. It follows
ZMK's `col2row` convention: KSO columns drive the diode anodes and KSI rows sense
the cathodes.

`fw12_corne42_flex_concept.svg` is a connectivity drawing, not routed copper.
`fw12_corne42_matrix.csv` is the authoritative key/net allocation. A PCB designer
can import the key centers from the mechanical CSV, reproduce a measured donor
contact, and route the matrix after the Gen2 controller interface is known.

## Matrix organization

| Matrix rows | Physical group |
|---|---|
| KSI0–KSI2 | left main rows, outer to inner across KSO0–KSO5 |
| KSI3–KSI5 | right main rows, inner to outer across KSO0–KSO5 |
| KSI6 | left thumbs outer-to-inner, then right thumbs inner-to-outer |

Every key has one diode. For a two-layer flex concept, put column/contact features
on F.Cu, row buses on B.Cu, and use plated vias outside dome collapse areas. This
is only a starting topology; the fabricator must approve via size, bend zones,
coverlay openings, copper weight, and stiffeners.

## Provisional 28-pin donor allocation

The following map deliberately follows the public original Input Cover naming so
the concept has deterministic nets. **It must be compared to the Gen2 schematic
before layout release.**

| FPC pin(s) | Rev A use | Status |
|---|---|---|
| 1–7 | KSI0–KSI6 rows | provisional |
| 8 | KSI7 spare | provisional |
| 9–14 | KSO0–KSO5 columns | provisional |
| 15–26 | KSO6–KSO17 spare | provisional |
| 27–28 | CAPS_P / CAPS_N spare | provisional; backlight TBD |

If Gen2 exposes a different matrix or uses a serialized membrane/controller
interface, retain the physical allocation but redesign the tail and nets.

## Prototype stack-up for quotation

- 2-layer polyimide flex, finished thickness target 0.15–0.20 mm away from the
  stiffener.
- 18 µm rolled-annealed copper preferred; ENIG on exposed test/contact features.
- Polyimide coverlay both sides; no copper in measured fold/bend zones.
- FR-4 or polyimide stiffener at the FPC tail, thickness chosen to match the donor
  connector.
- 42 low-profile diodes; SOD-323 is shown in the BOM, but a flex assembler may
  recommend a smaller package.
- Contact finish and artwork must be selected after inspecting the donor dome.
  Carbon ink or hard gold may be more appropriate than bare ENIG for the final
  contact life requirement.

## Prototype BOM

| Ref | Qty | Provisional part/spec | Note |
|---|---:|---|---|
| D1–D42 | 42 | 1N4148W, SOD-323 | matrix isolation; cathode to KSI row |
| FPC1 | 1 | 28 contact, measured pitch | tail contacts, not a board-mounted connector |
| TP1–TP13 | 13 | exposed test pads | seven rows and six columns |
| FLEX1 | 1 | stack-up above | perimeter and tail need donor measurements |

## Release-blocking measurements

- Actual Gen2 FPC contact count, pitch, pin order, voltage, and signal direction.
- Exact dome contact geometry and required surface finish/contact resistance.
- Scissor-hook keepout, dome preload, key travel, and local carrier embossing.
- Tail route, bend radii, chassis keepouts, adhesive zones, and grounding method.
- Backlight LED topology, current limit, diffusion stack, and ZMK driver interface.

