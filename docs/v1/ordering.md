# Ordering the xyzroe eBus-TTL adapter (v1) assembled at JLCPCB

Source: <https://github.com/xyzroe/eBus-TTL-adapter> (© xyzroe, CC BY-NC-SA 4.0, non-commercial use
only). The xyzroe repository provides the Gerber files and an interactive BOM, but no BOM/CPL in
JLCPCB format. The files here fill that gap. They match a real JLCPCB order (Dec 2026), including the
parts JLC assigned and a rotation correction for D1 made by the JLC engineer, so a new order with these
files should not need any correction.

> The boards from that order have **not been tested yet**. Check the placement preview yourself.

## Files

| File | Content |
| --- | --- |
| [manufacturing/ebus-ttl-gerber-v0.3.zip](manufacturing/ebus-ttl-gerber-v0.3.zip) | original xyzroe Gerber v0.3, without `__MACOSX` and without `Drill_PTH_Through_Via.DRL` (that file only duplicates the 73 vias in `Drill_PTH_Through.DRL`) |
| [manufacturing/pcba-bom-jlc.csv](manufacturing/pcba-bom-jlc.csv) | JLC BOM, 27 SMD parts with LCSC numbers as assigned by JLC |
| [manufacturing/pcba-cpl-jlc.csv](manufacturing/pcba-cpl-jlc.csv) | JLC CPL, D1 (C42406051) at **0°** instead of 90° |
| [manufacturing/pcba-bom.csv](manufacturing/pcba-bom.csv) | generic BOM: 21 lines, 29 parts (27 SMD + 2 THT), manufacturer, MPN, LCSC number, original xyzroe part in the column "Original Design Part" |
| [manufacturing/pcba-cpl.csv](manufacturing/pcba-cpl.csv) | generic CPL incl. THT |
| [scripts/make_pcba_files.py](scripts/make_pcba_files.py) | generates the four CSV files from the iBOM data ([../../hardware/reference/xyzroe-ibom-pcbdata.json](../../hardware/reference/xyzroe-ibom-pcbdata.json)) |

The CPL positions are in mm in the **absolute Gerber coordinate system** (board from X 7.0–22.2 /
Y 50.3–93.0), all parts on top, verified against the drill holes of X1/X2. Rotations come from EasyEDA,
except D1. If you use other parts or another assembler, check the orientation of all polarised parts
(LEDs, diodes, D1, U1/U2, Y1, Q1/Q2) in the preview.

## Board data (from the Gerber files)

| Parameter | Value |
| --- | --- |
| Created with | EasyEDA v6.5.40, units mm |
| Size | **15.2 × 42.7 mm**, rectangle, no cut-outs |
| Layers | **2** (top + bottom copper) |
| Drills | plated only: 73 × 0.30 mm (vias), 4 × 1.0 mm (header X2), 2 × 1.6 mm (screw terminal X1) |
| Smallest drill | 0.30 mm, via pad 0.6 mm (annular ring 0.15 mm) |
| Trace width | 0.4 mm, plus copper pours |
| Solder mask | top and bottom |
| Silkscreen | top and bottom |
| Paste | top only (all SMD parts on top) |
| Special features | none: no castellation, no impedance control, no blind/buried vias, no edge plating |

## Order options (standard everywhere)

| Option | Choice |
| --- | --- |
| Layers | 2 |
| Material | FR-4, TG130–150 (standard) |
| Thickness | 1.6 mm |
| Outer copper | 35 µm (1 oz) |
| Surface finish | LeadFree HASL or ENIG (ENIG is slightly nicer for SOIC/SOP, but not required) |
| Solder mask colour | any, e.g. green |
| Silkscreen | white |
| Quantity | minimum (usually 5) |
| Panel | no, single boards |
| PCBA | Economic, top side, tooling holes "Added by JLCPCB", Confirm Parts Placement: Yes |
| THT (X1 screw terminal, X2 pin header) | not in the JLC BOM: solder them yourself, which is easy with a soldering iron and avoids the THT fee |

## Parts JLC assigned (differences to the original BOM)

| Ref | Original | JLC | Assessment |
| --- | --- | --- | --- |
| U1, U2 | LTV-357T-B (CTR 130–260 %) | ISOMICRON ICPL-356-50 (C42432283), SOP-4, DC input, CTR 200–400 % | fine, higher CTR is not critical |
| VD2, VD3 | PDZ7.5B (400 mW) | R+O BZT52C7V5S (C19077444), **200 mW** | VD3 (~95–125 mW) ok; VD2 carries pulse current while transmitting, less margin than the original |
| VD1 | SZMMSZ24T1G | R+O MMSZ5252B (C19077432), 24 V 500 mW | equivalent |
| D1 | ABS10 (C190798) | R+O ABS10 (C42406051), 1 kV 1 A | equivalent |
| Q1, Q2 | BC817 (45 V) | JSCJ **S8050 J3Y** (C2146), 25 V 500 mA | ok, less margin (see below) |
| Y1 | LM2903DT (−40…125 °C) | onsemi **LM393DR2G** (C7955), SOIC-8 | same pinout, only 0…70 °C; not critical indoors |
| C1 | 470 nF 0805 | Samsung CL21B474KBFNNNE (C13967), 50 V X7R | equivalent |
| R1–R14 | 0603 1 % | UNI-ROYAL 0603WAF… | equivalent |
| LED RX / TX | green / red | KENTO KT-0805G (C2297) / Nationstar NCD0805R1 (C84256) | equivalent |

S8050 instead of BC817: same SOT-23 pinout (1 B, 2 E, 3 C), hFE 200–350. Q2 (series regulator) sees at
most ~17 V (VBUS − 6.8 V). Q1 is in series with VD2 and stays below VBUS. VD1 limits VBUS to ≤ 25.2 V.
So 25 V VCEO is enough, but with less margin than the 45 V of the BC817.

The JLC order overview only showed Q1/Q2 and Y1 as "BC817" and "LM2903DT" (the Comment column); the
actual parts were looked up on lcsc.com.

## Placement check

The JLC engineer changed **only D1 (ABS10, C42406051)**: rotation **90° → 0°**. The 3D model of this
JLC part is rotated by 90° compared to the EasyEDA footprint. The CPL in this folder already contains
the correction. Expected orientation in the preview:

- D1: − top left (GND\*), + top right (VBUS), ~ at the bottom towards the screw terminal.
- U1/U2 (pin 1 = anode): U2 bottom left at R10, U1 top right at R12.
- Y1: pin 1 bottom left.
- VD1/VD2/VD3: cathode at VBUS or at the Q2 base. LEDs: cathode at the bottom.

If you choose a different LCSC part for D1, check its rotation in the preview again.

## SMD parts of the original design

The THT list in [README.md](README.md#parts-list) does **not** fit this board. Packages according to
the iBOM:

| Ref | Value | Package |
| --- | --- | --- |
| Q1, Q2 | BC817 | SOT-23 |
| Y1 | LM2903DT | SOIC-8 |
| U1, U2 | LTV357T-B | SOP-4 |
| D1 | ABS10 (LCSC C190798) | ABS SMD 4-pin |
| VD1 | SZMMSZ24T1G (Zener 24 V) | SOD-123 |
| VD2, VD3 | PDZ7.5B (Zener 7.5 V) | SOD-323 |
| R1 | 20 kΩ | 0603 |
| R2 | 1 kΩ | 0603 |
| R3, R5 | 51 kΩ | 0603 |
| R4, R10 | 2.2 kΩ | 0603 |
| R6 | 360 kΩ | 0603 |
| R7, R8 | 100 kΩ | 0603 |
| R9 | 1.5 MΩ | 0603 |
| R11 | 10 kΩ (optionally 4.7 kΩ) | 0603 |
| R12, R13, R14 | 270 Ω | 0603 |
| C1 | 470 nF | 0805 |
| C2 | 100 nF | 0603 |
| LED TX / RX | red / green | 0805 |
| X1 | screw terminal 5.08 mm 2-pin | THT |
| X2 | pin header 1×4, 2.54 mm | THT |

## Prompt for Claude in the browser (JLCPCB)

Open jlcpcb.com, log in, start Claude in the browser and paste the prompt. Replace `<YOUR COUNTRY>`.
You upload the three files yourself when Claude asks: `ebus-ttl-gerber-v0.3.zip`, `pcba-bom-jlc.csv`,
`pcba-cpl-jlc.csv`. Claude only fills the cart; ordering and paying is up to you.

```text
Configure a PCB WITH assembly (PCBA) on jlcpcb.com. I will upload the files myself when you ask
me to - wait until each upload is done.

1. Gerber: "ebus-ttl-gerber-v0.3.zip". After the upload check: detected size 15.2 x 42.7 mm,
   2 layers, Gerber viewer without errors.
2. PCB options:
   - Base Material: FR-4, Layers: 2, PCB Qty: 5, Product Type: Industrial/Consumer
   - Different Design: 1, Delivery Format: Single PCB
   - PCB Thickness: 1.6 mm, PCB Color: Green, Silkscreen: White
   - Surface Finish: LeadFree HASL
   - Outer Copper Weight: 1 oz, Via Covering: Tented
   - Mark on PCB / order number: "Remove Mark" only if free, otherwise leave the default
   - All other options default, no extras (no castellated holes, no impedance control,
     no gold fingers, no edge plating)
3. Enable PCB Assembly:
   - PCBA Type: Economic, Assembly Side: Top Side, PCBA Qty: 2
   - Tooling holes: Added by JLCPCB, Confirm Parts Placement: Yes
   - Stencil: do not order separately
4. BOM: "pcba-bom-jlc.csv", CPL: "pcba-cpl-jlc.csv". Column mapping:
   Comment=Comment, Designator=Designator, Footprint=Footprint; in the CPL Mid X/Mid Y/Layer/Rotation.
5. Part matching: keep the LCSC numbers from the BOM. For every line without a match or out of
   stock, pick a suitable part in stock that meets the value and package from "Manufacturer Part"
   and "Footprint", preferably a Basic Part. Requirements:
   - resistors 0603, 1 %; C1 470 nF 0805 >= 25 V X7R; C2 100 nF 0603 >= 25 V X7R
   - Q1/Q2 BC817 or S8050 (SOT-23), Y1 LM2903/LM393 (SOIC-8), U1/U2 LTV-357T-compatible (SOP-4)
   - VD1 Zener 24 V SOD-123, VD2/VD3 Zener 7.5 V SOD-323, D1 = C42406051 (ABS10, rotation 0°)
   - LEDs 0805 red (TX) and green (RX)
   At the end list every assignment (designator -> LCSC number, Basic/Extended, price) and mark
   parts that are out of stock or do not match exactly.
6. Placement preview: check that polarised parts are oriented correctly (pin-1 dot of Y1, U1, U2;
   cathode of VD1-VD3 and the LEDs; orientation of D1, Q1, Q2) and all parts sit on their pads.
   Expected: D1 minus top left, plus top right, ~ towards the screw terminal; Y1 pin 1 bottom left;
   U2 pin 1 bottom left at R10, U1 pin 1 top right at R12; LED cathodes at the bottom.
   Correct the rotation in the preview where needed and tell me which parts you changed.
7. Shipping to <YOUR COUNTRY>: cheapest option with tracking.

Report the total price (PCB, assembly, parts, shipping) and the delivery time.
Put the order into the cart at most - do NOT order and do NOT pay.
```
