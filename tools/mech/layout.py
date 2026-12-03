"""Dimensions shared by the electronics enclosure, the reference models and the checks.

Enclosure frame
---------------
The enclosure is drawn in the frame of the OpenScan base, seen from outside:

    X  along the scanner, the same axis and zero as in the OpenScan STEP files (rotor axis at X = 0)
    Y  height above the underside of the base (the table)
    Z  outwards from the base; Z = 0 is the face of the three screw tabs the cover plate rests on

The plate is 2 mm thick, so its outer face (Z = 2) is flush with the rim of the base.

Board frame
-----------
KiCad coordinates of the HAT, which are also the Raspberry Pi's: origin at the corner next to
header pin 1, x_b along the 40-pin header, y_b towards the HDMI edge. In the enclosure the stack is
turned by 180 degrees, so that the HDMI edge points up and the USB/Ethernet/DC side to the left:

    X = BOARD_XC - x_b        Y = BOARD_Y0 + y_b
"""

# --- interface to the OpenScan base, measured on the V2.4 STEP files -------------------------------

OPENSCAN = {
    # Outline of the opening in the base as OpenScan's own base cover fills it (0.1 mm play all round),
    # the three M3 screw positions, both as (X, Y above the underside of the base).
    "mini": {
        "outline": [
            (-85.44, 0.0),
            ("L", (40.15, 0.0)),
            ("L", (40.15, 47.40)),
            ("A", (22.25, 47.40), (39.07, 53.52)),
            ("L", (34.62, 65.73)),
            ("A", (31.80, 64.71), (30.91, 67.57)),
            ("A", (0.0, 167.0), (-62.76, 83.92)),
            ("A", (-64.57, 81.53), (-66.88, 83.45)),
            ("L", (-74.34, 74.49)),
            ("A", (-37.54, 43.83), (-85.44, 43.83)),
        ],
        "screws": [(-81.79, 3.75), (-41.33, 67.22), (36.50, 3.75)],
        "base_bottom_z": -167.0,
    },
    "midi": {
        "outline": [
            (-104.57, 0.0),
            ("L", (57.25, 0.0)),
            ("L", (57.25, 50.41)),
            ("A", (39.35, 50.41), (56.17, 56.53)),
            ("L", (51.73, 68.72)),
            ("A", (48.92, 67.69), (47.98, 70.55)),
            ("A", (0.0, 217.0), (-82.61, 86.89)),
            ("A", (-84.21, 84.36), (-86.69, 86.05)),
            ("L", (-96.25, 72.02)),
            ("A", (-56.67, 45.05), (-104.57, 45.05)),
        ],
        "screws": [(-100.92, 3.75), (-60.46, 71.03), (53.60, 3.75)],
        "base_bottom_z": -217.0,
    },
}
SEAT_Y_OPENSCAN = -42.0     # OpenScan y of the tab faces (our Z = 0); our Z = SEAT_Y_OPENSCAN - y

# --- enclosure ---------------------------------------------------------------------------------------

PLATE_T = 2.0
WALL = 2.0
BOX_X0, BOX_X1 = -77.0, 29.0
BOX_Y0, BOX_Y1 = 0.5, 62.5
TRAY_WALL_Z = 5.5           # top of the low wall on the plate; the cover sits on it
ROOF_T = 2.0

BOARD_XC = 11.0
BOARD_Y0 = 3.0

# --- the stack ---------------------------------------------------------------------------------------

BOSS_H = 5.0                # Pi stands this far above the plate
PI_T = 1.4
STACK = 22.0                # top of the Pi PCB to the underside of the HAT: header + riser. MEASURE.
HAT_T = 1.6
ROOF_CLEAR = 18.0           # HAT top to the inside of the roof: plugged XH connector + wire bend, 10 mm fan

Z_PI_BOT = PLATE_T + BOSS_H
Z_PI_TOP = Z_PI_BOT + PI_T
Z_HAT_BOT = Z_PI_TOP + STACK
Z_HAT_TOP = Z_HAT_BOT + HAT_T
Z_ROOF_IN = Z_HAT_TOP + ROOF_CLEAR
Z_ROOF_OUT = Z_ROOF_IN + ROOF_T

PI_HOLES_B = [(3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)]

# Cover screws: M3x8 through an ear on the cover into an M3x4x5 heat-set insert in the plate.
EARS = [(33.5, 12.0), (33.5, 50.0), (-68.0, 67.0)]
EAR_R = 4.5
EAR_T = 4.0             # M3x8 minus this leaves 4 mm of thread, the length of the insert

# 30 mm fan under the roof, over the two stepper drivers (board coordinates of its centre)
FAN_B = (25.0, 24.0)
FAN_SIZE = 30.0
FAN_HOLE_PITCH = 24.0
FAN_T = 10.0

# Cable slot through the plate, in the chamber beside the SD-card end of the boards
SLOT = (15.0, 8.0, 25.0, 54.0)


def board_to_box(xb, yb):
    return BOARD_XC - xb, BOARD_Y0 + yb
