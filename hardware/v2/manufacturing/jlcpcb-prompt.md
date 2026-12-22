# Prompt for Claude in the browser: configure eBUS-C6 v2.3 at JLCPCB

How to use it:

1. Open jlcpcb.com in Chrome and log in.
2. Start Claude in the browser and paste the prompt below.
3. Upload the three files from this folder yourself when Claude asks for them:
   [ebus-c6-v2.3-gerber.zip](ebus-c6-v2.3-gerber.zip), [ebus-c6-v2.3-bom-jlc.csv](ebus-c6-v2.3-bom-jlc.csv) and
   [ebus-c6-v2.3-cpl-jlc.csv](ebus-c6-v2.3-cpl-jlc.csv).

Claude only puts the order into the cart. Placing the order and paying is up to you.
Before pasting, replace `<YOUR COUNTRY>` in step 6 with your shipping country.

```text
You are helping me configure an assembled printed circuit board (PCB + PCBA) on jlcpcb.com.
Project: "eBUS-C6 v2.3", an eBUS adapter with an ESP32-C6-WROOM-1 module, 2 layers, all SMD parts on
top, no THT parts. The goal is "Economic PCBA". According to the JLC part pages, all parts are
"PCBA Type: Economic and Standard".

Ground rules:
- I upload the files MYSELF. Tell me each time which file I should upload now, and wait until the
  upload is finished. Do not open file dialogs and do not search for files on my computer.
- Do not replace any parts and do not change any LCSC numbers without my consent.
- If JLC shows a notice, warning or question, quote it to me verbatim and ask before confirming it.
  Exception: the notices marked as "expected" below.
- Do NOT order, do NOT pay, do not enter any payment or address data. At most "Save to Cart".

Step 1 – Gerber
- On jlcpcb.com "Order Now" / "Instant Quote", then "Add gerber file".
- I upload: ebus-c6-v2.3-gerber.zip
- Then check: detected size 32 x 80.8 mm (± 0.2 mm), 2 layers. Open the Gerber viewer and confirm
  that top, bottom, silkscreen and drill holes are visible and no errors are reported. Tell me the
  detected size.

Step 2 – PCB options (everything else at default)
- Base Material: FR-4
- Layers: 2
- Dimensions: as detected (32 x 80.8 mm)
- PCB Qty: 5
- Product Type: Industrial/Consumer electronics
- Different Design: 1
- Delivery Format: Single PCB
- PCB Thickness: 1.6 mm
- PCB Color: Green
- Silkscreen: White
- Material Type: FR4-Standard TG 135-140 (or the default)
- Surface Finish: LeadFree HASL. NOTE: JLC selects OSP by default. Actively select "LeadFree HASL"
  (surcharge about EUR 1.10, expected).
- Outer Copper Weight: 1 oz
- Via Covering: Tented
- Min via hole size/diameter: 0.3 mm / (0.4/0.45 mm) – this is the free default; the smallest vias
  on the board are 0.3 mm drill / 0.5 mm diameter
- Board Outline Tolerance: Standard (±0.2 mm)
- Mark on PCB: "Remove Mark" if free; otherwise default and tell me
- Electrical Test: Flying Probe Fully Test (default)
- No extras: no castellated holes, no impedance control, no gold fingers, no edge plating, no paper
  between PCBs, no stencil order

Step 3 – Enable PCB Assembly
- PCBA Type: Economic. If JLC does not offer "Economic", switches to "Standard", adds edge rails or
  changes the board size (v2.1 was set to 70 x 73 mm this way): STOP, confirm nothing, and report the
  notice to me verbatim.
- Assembly Side: Top Side
- PCBA Qty: 5
- Tooling holes: Added by JLCPCB
- Confirm Parts Placement: Yes. A dialog appears: without approval within 72 h, JLC starts production
  automatically; there is an option "Do not confirm automatically". Expected (no need to ask): leave
  this option OFF (unchecked), JLC should approve automatically after 72 h. Confirm the dialog that way.
- Expected (no need to ask): with assembly, "PCB Build Time" automatically switches to
  "24 hours (PCBA Only)", at no extra cost.
- Everything else at default. Continue with "Next" until the BOM/CPL upload.

Step 4 – BOM and CPL
- I upload: BOM = ebus-c6-v2.3-bom-jlc.csv, CPL = ebus-c6-v2.3-cpl-jlc.csv
- If JLC asks for the column mapping:
  BOM: Comment = Comment, Designator = Designator, Footprint = Footprint, LCSC Part # = JLCPCB Part #
  CPL: Designator = Designator, Mid X = Mid X, Mid Y = Mid Y, Layer = Layer, Rotation = Rotation
- Expected: 32 BOM lines, 51 parts. Every line has an LCSC number, every LCSC number appears in only
  ONE line, and every line has only ONE designator prefix (e.g. "LED1,LED2", "SW1,SW2", "U1,U2"). The
  LEDs are called LED1, LED2, LED3 (in v2.1: LED1, RX, TX).
- In v2.1 the line "LED1,RX" was not auto-selected ("There may be multiple types of parts, but one
  type of part has been matched. Please check."). Since v2.2 this should no longer happen. If this
  notice or "Multiple lines in the BOM have been matched to the same part" appears anyway, tell me.
- Check every line: is the part found, in stock (quantity >= 5 x count per board) and selected for
  assembly ("Confirm"/checkmark)? Keep the LCSC numbers unchanged.
- Intentionally NOT in the BOM and not to be assembled: X1 (two eBUS through-holes), J2 (four
  through-holes for an I2C pin header) and test pads TP1–TP9. There is no THT assembly.
- Important parts that must be present:
  U3 = C5366877 (ESP32-C6-WROOM-1-N8), J1 = C165948 (USB-C), U4 = C7420376 (SRV05-4),
  U5 = C6186 (AMS1117-3.3), U1/U2 = C42432283 (optocoupler ICPL-356), Y1 = C7955 (LM393),
  D1 = C2488 (rectifier MB10S), Q1/Q2 = C8512 (MMBT2222A), VD1 = C22395561 (Zener 27 V),
  VD2 = C19077478 (Zener 7.5 V 1 W), VD3 = C5338313 (Zener 7.5 V 2 %),
  LED1/LED2 = C2296 (yellow), LED3 = C84256 (red)
- Expected extended parts WITH a loading fee (4 lines): J1 C165948, VD3 C5338313, U3 C5366877, F1 C69688.
- Expected "Preferred Extended" parts WITHOUT a loading fee on Economic PCBA (4 lines): VD1 C22395561,
  VD2 C19077478, U4 C7420376, U1/U2 C42432283. If JLC charges a fee for any of them, tell me.
- Everything else should be "Basic"; if any other part is Extended, tell me.
- If a part is missing, out of stock, only available as "Global Sourcing"/pre-order, shows
  "Standard Only" / "X-ray Inspection: Required", or JLC suggests a replacement: do NOT replace it
  yourself, report the line and the reason to me.
- At the end, list the extended parts for me (designator, LCSC number, setup fee).

Step 5 – Component placement preview
The board is oriented with USB-C (J1) at the top on the narrow edge and the two eBUS through-holes at
the bottom. The ESP module U3 lies horizontally in the upper third, its antenna at the RIGHT long
edge. To the left of the module are the J2 through-holes and the BOOT button. In the preview, check
for every part that it sits centred on its pads. For polarized parts, check the position of pin 1 or
the cathode. The positions refer to this view (USB-C at the top):

  Part   What                        Pin 1 dot / marking is at
  U3     ESP32-C6-WROOM-1 (horiz.)   antenna points RIGHT, flush with the right edge;
                                     pin 1 top right (next to the antenna), pins 1–14 top, 15–28 bottom
  J1     USB-C receptacle            opening points UP, receptacle flush with the top edge
  U4     SRV05-4 (SOT-23-6L)         pin 1 bottom left
  U5     AMS1117-3.3 (SOT-223)       large tab on the LEFT, three pins on the right
  U1     optocoupler TX (SOP-4)      pin 1 top right
  U2     optocoupler RX (SOP-4)      pin 1 bottom left
  Y1     LM393 (SOIC-8)              pin 1 bottom left
  Q1,Q2  MMBT2222A (SOT-23)          single pin (collector) points LEFT, pin 1 bottom right
  D1     rectifier MB10S             4 pads, 2 on the left and 2 on the right; "+" top left (silk "+"),
                                     "-" bottom left (silk "-"), AC on the right
  VD1    Zener 27 V (SOD-123)        cathode bar at the BOTTOM. In the JLC library pin 1 of this part is
                                     the ANODE, so the pin 1 dot is at the TOP. CPL rotation: 270
  VD2    Zener 7.5 V (SMA)           cathode bar on the LEFT
  VD3    Zener 7.5 V (SOD-323)       cathode bar on the LEFT
  LED1   LED yellow (0805), status   vertical, cathode at the BOTTOM (new in v2.2)
  LED2   LED yellow (0805), silk "RX" cathode on the LEFT
  LED3   LED red (0805), silk "TX"   cathode on the LEFT

- Check U3 in particular: the module is new (v2.1: ESP32-C6-MINI-1). The antenna (end without pads)
  must be at the right board edge, the 28 pads at the top and bottom on the board's pads.
- Also check D1 (on a v1 order the JLC engineer rotated a rectifier by 90°), U1/U2 (optocouplers
  across the light isolation gap) and the SMA diode VD2.
- Expected (confirm without asking): J1 overhangs the top board edge by about 1.2 mm (USB-C housing),
  and the ESP module U3 is flush with the right edge.
- If a part looks rotated or shifted, correct it in the preview. Report every correction to me
  (designator, old and new rotation or offset).

Step 6 – Shipping and summary
- Shipping to <YOUR COUNTRY>: the cheapest option with tracking.
- Put everything in the cart ("Save to Cart"), but do NOT order.
- Report to me:
  * PCB price, assembly price (incl. setup/extended part fees), component cost, shipping, total
  * PCBA type according to the cart (must be "Economic")
  * production and delivery time
  * all part problems from step 4 and all corrections from step 5
  * which notices or warnings JLC showed, and confirm that "Do not confirm automatically" is off
```
