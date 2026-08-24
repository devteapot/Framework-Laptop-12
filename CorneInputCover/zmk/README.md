# ZMK integration

These files define the part of the firmware that can be completed without the
Framework Laptop 12 Gen2 controller sources:

- `fw12_corne42-layouts.dtsi`: 7-by-6 matrix transform plus the 42-key physical
  layout used by ZMK Studio.
- `fw12_corne42.keymap`: a conservative QWERTY base, navigation/function layer,
  and number/symbol layer.
- `fw12_corne42.conf`: optional Studio settings.

The physical/keymap order is three rows of 12 keys followed by six thumbs:

```text
L00 L01 L02 L03 L04 L05   R05 R04 R03 R02 R01 R00
L10 L11 L12 L13 L14 L15   R15 R14 R13 R12 R11 R10
L20 L21 L22 L23 L24 L25   R25 R24 R23 R22 R21 R20
              LT0 LT1 LT2 RT2 RT1 RT0
```

## Binding to the Gen2 board

Once Framework publishes the board/shield definition, include the generated
layout file from that definition and select it:

```dts
#include "fw12_corne42-layouts.dtsi"

/ {
    chosen {
        zmk,physical-layout = &fw12_corne42_layout;
    };
};
```

The board must also define/select its actual `zmk,kscan` node. If it is a direct
GPIO matrix and preserves the published original naming, its intended logic is:

```dts
kscan0: kscan_0 {
    compatible = "zmk,kscan-gpio-matrix";
    diode-direction = "col2row";
    /* row-gpios = KSI0..KSI6: controller inputs with pull-down */
    /* col-gpios = KSO0..KSO5: controller outputs, active high */
};
```

Do not invent the GPIO phandles or flash this fragment by itself. Framework may
use an internal scanner, sideband transport, different diode direction, or a
custom input driver. In that case only the kscan binding changes; the physical
layout, logical key order, and keymap remain reusable.

`CONFIG_ZMK_STUDIO=y` is supplied because the announced Input Cover is intended
to be reprogrammable. Whether Studio is exposed over USB, BLE, or an internal
transport is a Gen2 board-level decision.

