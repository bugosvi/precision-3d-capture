"""Generate the Scanner HAT schematic (KiCad 9 project, five sheets)."""

from __future__ import annotations

from schgen.draw import C0603, C0805, C1210, R0603, R0805, R1206, Draw
from schgen.sch import Project, Schematic, uid

NAME = "scanner-hat"
LIB = "scanner"

XH2 = "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical"
XH3 = "Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical"
XH4 = "Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical"
PH3 = "Connector_JST:JST_PH_B3B-PH-K_1x03_P2.00mm_Vertical"
SOIC8 = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"


def mpn(part, mfr, **extra):
    out = {"MPN": part, "Manufacturer": mfr}
    out.update(extra)
    return out


def spec(text):
    return {"Spec": text}


def ao4407a(d: Draw, ref, x, y):
    return d.part(
        f"{LIB}:AO4407A", ref, "AO4407A", x, y, rot=90,
        base=("Transistor_FET", "FDS9435A"),
        base_props={
            "Value": "AO4407A",
            "Datasheet": "https://www.aosmd.com/pdfs/datasheet/AO4407A.pdf",
            "Description": "-12A Id, -30V Vds, P-Channel MOSFET, 13mOhm Ron at -10V, +-25V Vgs, SO-8",
        },
        footprint=SOIC8, fields=mpn("AO4407A", "Alpha & Omega"),
        ref_at=(-2.5, -2.3, "center"), val_at=(1.5, -2.3, "center"),
    )


# --------------------------------------------------------------------------
# Sheet 2: power
# --------------------------------------------------------------------------
def power_sheet(proj, sid):
    s = Schematic(proj, "power.kicad_sch", "Power", 2, sheet_uuid=sid)
    d = Draw(s)

    # ---- 12 V input and protection ------------------------------------
    d.box(8, 12, 66, 46, "12 V INPUT AND PROTECTION")
    d.text("12 V DC, centre positive, 5.5 x 2.1 mm.\n"
           "Supply rating: 12 V / 5 A (60 W) recommended.", (9.5, 15.5))
    j1 = d.part("Connector:Barrel_Jack_Switch", "J1", "12V DC IN", 16, 25,
                footprint="Connector_BarrelJack:BarrelJack_Horizontal",
                fields=spec("DC-005 style, 5.5/2.1 mm, 5 A"),
                ref_at=(-3, -3.6), val_at=(-3, 3.6))
    d.wire(j1.p(3), (20, 25), (20, 26))
    d.wire(j1.p(2), (20, 26), (20, 29))
    d.dot((20, 26))
    d.gnd((20, 29))

    f1 = d.two("Device:Fuse", "F1", "5A slow", (24, 24), "r",
               footprint="Fuse:Fuse_Littelfuse-NANO2-451_453",
               fields=mpn("0452005.MRL", "Littelfuse"))
    d.wire(j1.p(1), f1.p(1))
    d.label("VIN_RAW", (19.5, 24))

    q1 = ao4407a(d, "Q1", 32, 25)
    d.wire(f1.p(2), q1.p(5))
    d.label("VIN_FUSED", (27, 24), "u")

    rail = 24
    d.wire(q1.p(1), (37, rail), (43, rail), (49, rail), (55, rail), (59, rail), (62, rail))
    d.dot((37, rail), (43, rail), (49, rail), (55, rail), (59, rail))

    d1 = d.D("Device:D_Zener", "D1", "BZT52C10", (37, rail), "d",
             footprint="Diode_SMD:D_SOD-123", fields=mpn("BZT52C10-7-F", "Diodes Inc."))
    d.wire(q1.p(4), d1.p(2))
    r1 = d.R("R1", "47k", q1.p(4), "d")
    d.dot(q1.p(4))
    d.gnd(r1.p(2))

    d2 = d.D(f"{LIB}:SMBJ15A", "D2", "SMBJ15A", (43, rail), "d",
             base=("Diode", "SMAJ15A"),
             base_props={"Value": "SMBJ15A", "Footprint": "Diode_SMD:D_SMB",
                         "Description": "600W unidirectional Transient Voltage Suppressor, 15.0Vr, SMB(DO-214AA)"},
             footprint="Diode_SMD:D_SMB", fields=mpn("SMBJ15A", "Littelfuse / Bourns"))
    d.gnd(d2.p(2))

    c1 = d.CP("C1", "470u 35V", (49, rail), "d", "Capacitor_SMD:CP_Elec_10x10.5",
              fields=spec("Aluminium electrolytic, low ESR, 105C"))
    d.gnd(c1.p(2))
    c2 = d.C("C2", "100n", (55, rail), "d", fields=spec("50V X7R"))
    d.gnd(c2.p(2))
    d.flag((59, rail))
    d.power("+12V", (62, rail))
    d.text("Q1: reverse-polarity protection (body diode conducts, then the channel).\n"
           "D1/R1 clamp Vgs to 10 V.  D2 clamps supply and motor transients\n"
           "below the 29 V limit of the TMC2209.", (9.5, 36))

    # ---- 5 V buck -------------------------------------------------------
    d.box(70, 12, 158, 46, "5 V / 5 A BUCK (TPS5450, 500 kHz)")
    rin = 22
    u1 = d.part(
        f"{LIB}:TPS5450DDA", "U1", "TPS5450DDA", 98, 24,
        base=("Regulator_Switching", "TPS5430DDA"),
        base_props={"Value": "TPS5450DDA", "Datasheet": "https://www.ti.com/lit/ds/symlink/tps5450.pdf",
                    "Description": "5A, 5.5-36V input step-down converter, 500kHz, internal compensation, SO-PowerPAD-8"},
        fields=mpn("TPS5450DDAR", "Texas Instruments"),
        ref_at=(-4, -4.8), val_at=(0.5, -4.8))
    d.power("+12V", (73, rin))
    d.wire((73, rin), (76, rin), (82, rin), (88, rin), u1.p(7))
    d.dot((76, rin), (82, rin), (88, rin))
    for ref, x in (("C3", 76), ("C4", 82)):
        c = d.C(ref, "10u 50V", (x, rin), "d", fp=C1210, fields=spec("50V X7R 1210"))
        d.gnd(c.p(2))
    c5 = d.C("C5", "100n", (88, rin), "d", fields=spec("50V X7R"))
    d.gnd(c5.p(2))
    d.nc(u1.p(5))
    d.wire(u1.p(6), (97, 29), (98, 29))
    d.wire(u1.p(9), (98, 29))
    d.dot((98, 29))
    d.gnd((98, 29))

    sw = 24
    c6 = d.C("C6", "10n", (105, 20), "r", fields=spec("50V X7R"))
    d.wire(u1.p(1), (104, 22), (104, 20), c6.p(1))
    d.wire(c6.p(2), (108, sw))
    l1 = d.two("Device:L", "L1", "15uH", (119, sw), "r",
               footprint="Inductor_SMD:L_Bourns_SRP1038C_10.0x10.0mm",
               fields=spec("15 uH +-20%, Isat >= 6 A, DCR <= 45 mOhm, shielded, 10x10 mm"))
    d.wire(u1.p(8), (108, sw), (113, sw), l1.p(1))
    d.dot((108, sw), (113, sw))
    d.label("SW", (109, sw))
    d3 = d.D(f"{LIB}:B540C", "D3", "B540C", (113, sw), "d",
             base=("Diode", "B340"),
             base_props={"Value": "B540C", "Description": "40V 5A Schottky Barrier Rectifier Diode, SMC"},
             footprint="Diode_SMD:D_SMC", fields=mpn("B540C-13-F", "Diodes Inc."))
    d.gnd(d3.p(2))

    d.wire(l1.p(2), (126, sw), (131, sw), (137, sw), (143, sw), (147, sw), (150, sw))
    d.dot((126, sw), (131, sw), (137, sw), (143, sw), (147, sw))
    r2 = d.R("R2", "10k", (126, sw), "d", fields=spec("1%"))
    r3 = d.R("R3", "3.16k", r2.p(2), "d", fields=spec("1%"))
    d.gnd(r3.p(2))
    d.wire(r2.p(2), (124, 27))
    d.dot(r2.p(2))
    d.label("FB", (124, 27), "l")
    d.lab("FB", u1, 4)
    c7 = d.CP("C7", "330u 10V", (131, sw), "d", "Capacitor_Tantalum_SMD:CP_EIA-7343-31_Kemet-D",
              fields=mpn("T520D337M010ATE025", "KEMET", Spec="Polymer, ESR 15-40 mOhm (loop stability depends on it)"))
    d.gnd(c7.p(2))
    c8 = d.C("C8", "10u 16V", (137, sw), "d", fp=C0805, fields=spec("16V X7R 0805"))
    d.gnd(c8.p(2))
    c9 = d.C("C9", "100n", (143, sw), "d", fields=spec("50V X7R"))
    d.gnd(c9.p(2))
    d.flag((147, sw))
    d.glabel("5V_BUCK", (150, sw))
    d.text("Vout = 1.221 V x (1 + R2/R3) = 5.09 V (allows for the drop across Q2).\n"
           "EN floats: the converter starts as soon as 12 V is present.\n"
           "Values follow the TPS5450 datasheet 12 V to 5 V example (L = 15 uH, Cout = 330 uF polymer).",
           (71.5, 36))

    # ---- ideal diode ----------------------------------------------------
    d.box(8, 50, 64, 88, "IDEAL DIODE TO THE Pi 5 V RAIL")
    r5v = 58
    q2 = ao4407a(d, "Q2", 32, 59)
    d.glabel("5V_BUCK", (14, r5v), "l")
    d.wire((14, r5v), (22, r5v), q2.p(5))
    q3a = d.part("Transistor_BJT:DMMT5401", "Q3", "DMMT5401", 23, 66, rot=180, unit=1,
                 fields=mpn("DMMT5401-7-F", "Diodes Inc."),
                 ref_at=(-4.5, -0.6), val_at=(-4.5, 0.6), hide_value=True)
    q3b = d.part("Transistor_BJT:DMMT5401", "Q3", "DMMT5401", 41, 66, mirror="x", unit=2,
                 fields=mpn("DMMT5401-7-F", "Diodes Inc."),
                 ref_at=(2.5, -0.6), val_at=(2.5, 0.6))
    d.wire(q3a.p(6), (22, r5v))
    d.dot((22, r5v))
    d.wire(q2.p(1), (42, r5v), (48, r5v), (54, r5v))
    d.wire(q3b.p(5), (42, r5v))
    d.dot((42, r5v), (48, r5v))
    d.wire(q3a.p(2), (26, 66), q3b.p(3))
    d.wire(q3a.p(1), (22, 69), (26, 69), (26, 66))
    d.dot((26, 66), (22, 69))
    r4 = d.R("R4", "10k", (22, 69), "d")
    d.gnd(r4.p(2))
    d.wire(q2.p(4), (32, 71), (42, 71))
    d.wire(q3b.p(4), (42, 71))
    d.dot((42, 71))
    r5 = d.R("R5", "47k", (42, 71), "d")
    d.gnd(r5.p(2))
    r6 = d.R("R6", "1k", (48, r5v), "d")
    d4 = d.D("Device:LED", "D4", "green", (48, 64), "u",
             footprint="LED_SMD:LED_0603_1608Metric", fields=spec("0603 green, power indicator"))
    d.gnd(d4.p(1))
    d.power("+5V", (54, r5v))
    d.text("Same circuit as the Raspberry Pi HAT back-powering reference design.\n"
           "Q2 conducts from the buck to the Pi and blocks the other way, so a\n"
           "USB-C supply on the Pi cannot back-feed the HAT.", (9.5, 80))

    # ---- fan ------------------------------------------------------------
    d.box(68, 50, 100, 70, "FAN, 5 V (always on)")
    j2 = d.part("Connector_Generic:Conn_01x02", "J2", "FAN 5V", 86, 58,
                footprint="Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
                ref_at=(-0.5, -1.6), val_at=(-0.5, 2.6))
    d.glab("5V_BUCK", j2, 1, 2)
    d.wire(j2.p(2), (83, 59), (83, 61))
    d.gnd((83, 61))
    return s


# --------------------------------------------------------------------------
# Sheet 3: Raspberry Pi header and I/O
# --------------------------------------------------------------------------
def rpi_sheet(proj, sid):
    s = Schematic(proj, "rpi.kicad_sch", "Raspberry Pi header and I/O", 3, sheet_uuid=sid)
    d = Draw(s)

    d.box(8, 12, 86, 76, "RASPBERRY Pi 40-PIN HEADER")
    x, y = 46, 44
    j3 = d.part("Connector:Raspberry_Pi_4", "J3", "Raspberry Pi 4 (2x20 socket)", x, y,
                footprint="Connector_PinSocket_2.54mm:PinSocket_2x20_P2.54mm_Vertical",
                fields=spec("2x20 stacking socket, 8.5 mm body, fits a 40-pin Pi header"),
                ref_at=(-12.5, -12), val_at=(2, 12))
    left = {
        32: ("LIGHT_PWM_A", True), 33: ("LIGHT_PWM_B", True),
        8: ("PI_TXD", False), 10: ("TMC_UART", True),
        36: ("STEP_T", True), 11: ("PI_ENDSTOP_R", False),
        38: ("PI_DIAG_R", False), 40: ("PI_DIAG_T", False),
        15: ("MOT_EN_N", True), 16: ("DIR_R", True),
        22: ("PI_ENDSTOP_T", False), 13: ("STEP_R", True),
        29: ("PI_TRIG", False), 31: ("DIR_T", True),
    }
    for pin, (net, glob) in left.items():
        # global labels sit further out so they clear the local label texts
        d.lab(net, j3, pin, 9 if glob and j3.out(pin)[0] < 0 else 2, glob=glob)
    for pin in (12, 35, 18, 37, 27, 28, 3, 5, 7, 26, 24, 21, 19, 23):
        d.nc(j3.p(pin))
    p5 = j3.p(2)
    d.wire(p5, (p5[0] + 3, p5[1]), (p5[0] + 3, p5[1] - 2))
    d.power("+5V", (p5[0] + 3, p5[1] - 2))
    p3 = j3.p(1)
    d.wire(p3, (p3[0] + 7, p3[1]), (p3[0] + 7, p3[1] - 3))
    d.power("+3V3", (p3[0] + 7, p3[1] - 3))
    d.pwr("GND", j3, 6)
    d.text("GPIO numbers are BCM.  Motor, endstop and trigger pins match the\n"
           "OpenScan 'Blackshield' defaults; lights use the hardware PWM pins.\n"
           "ID_SD / ID_SC are left open (no HAT EEPROM).", (9.5, 70))

    # ---- endstops -------------------------------------------------------
    d.box(90, 12, 150, 44, "ENDSTOPS (switch to GND or 3V3 sensor)")

    def endstop(ox, oy, net, jref, rpu, rser, cref, title):
        d.label(net, (ox, oy), "l")
        d.wire((ox, oy), (ox + 2, oy), (ox + 5, oy))
        c = d.C(cref, "100n", (ox + 2, oy), "d", fields=spec("50V X7R"))
        d.gnd(c.p(2))
        rs = d.R(rser, "1k", (ox + 5, oy), "r")
        j = d.part("Connector_Generic:Conn_01x03", jref, title, ox + 16, oy, footprint=XH3,
                   ref_at=(-0.5, -2.6), val_at=(-0.5, 2.6))
        d.wire(rs.p(2), (ox + 10, oy), j.p(2))
        rp = d.R(rpu, "10k", (ox + 10, oy - 3), "d", ref_at=(-1, -0.5, "right"), val_at=(-1, 0.5, "right"))
        d.wire((ox + 10, oy - 4), rp.p(1), (ox + 12, oy - 3), (ox + 12, oy - 1), j.p(1))
        d.power("+3V3", (ox + 10, oy - 4))
        d.wire(j.p(3), (ox + 12, oy + 1), (ox + 12, oy + 3))
        d.gnd((ox + 12, oy + 3))
        d.dot((ox + 2, oy), (ox + 10, oy), (ox + 10, oy - 3))

    endstop(104, 22, "PI_ENDSTOP_R", "J4", "R7", "R8", "C10", "ENDSTOP ROTOR")
    endstop(104, 36, "PI_ENDSTOP_T", "J5", "R9", "R10", "C11", "ENDSTOP TABLE")

    # ---- StallGuard DIAG ------------------------------------------------
    d.box(90, 48, 150, 66, "STALLGUARD DIAG (sensorless homing)")

    def diag(ox, oy, src, dst, rser, rpd):
        d.glabel(src, (ox, oy), "l")
        d.wire((ox, oy), (ox + 2, oy), (ox + 5, oy))
        rp = d.R(rpd, "10k", (ox + 2, oy), "d")
        d.gnd(rp.p(2))
        rs = d.R(rser, "1k", (ox + 5, oy), "r")
        d.wire(rs.p(2), (ox + 10, oy))
        d.label(dst, (ox + 10, oy))
        d.dot((ox + 2, oy))

    diag(100, 54, "DIAG_R", "PI_DIAG_R", "R11", "R13")
    diag(126, 54, "DIAG_T", "PI_DIAG_T", "R12", "R14")

    # ---- UART and enable ------------------------------------------------
    d.box(90, 70, 150, 86, "TMC2209 UART (single wire) AND MOTOR ENABLE")
    d.label("PI_TXD", (98, 78), "l")
    r15 = d.R("R15", "1k", (100, 78), "r")
    d.wire((98, 78), r15.p(1))
    d.wire(r15.p(2), (106, 78))
    d.glabel("TMC_UART", (106, 78))
    d.text("Pi RXD (GPIO15) is tied\nstraight to TMC_UART.", (92, 81.5))
    r16 = d.R("R16", "4.7k", (132, 75), "d")
    d.power("+3V3", r16.p(1))
    d.wire(r16.p(2), (136, 78))
    d.glabel("MOT_EN_N", (136, 78))
    d.text("Pull-up keeps both drivers\ndisabled until the Pi drives\nGPIO22 low.", (126, 81.5))

    # ---- camera trigger -------------------------------------------------
    d.box(8, 80, 86, 100, "EXTERNAL CAMERA TRIGGER (isolated)")
    ox, oy = 18, 89
    d.label("PI_TRIG", (ox, oy), "l")
    d.wire((ox, oy), (ox + 2, oy), (ox + 5, oy))
    r17 = d.R("R17", "10k", (ox + 2, oy), "d")
    d.gnd(r17.p(2))
    d.dot((ox + 2, oy))
    r18 = d.R("R18", "330R", (ox + 5, oy), "r")
    u2 = d.part("Isolator:TLP291", "U2", "TLP291", ox + 13, oy + 1,
                footprint="Package_SO:SOIC-4_4.55x2.6mm_P1.27mm",
                fields=mpn("TLP291", "Toshiba", Spec="CTR rank GB (100 % min)"),
                ref_at=(-2.5, -3.2), val_at=(-2.5, 3.2))
    d.wire(r18.p(2), u2.p(1))
    d.wire(u2.p(2), (ox + 9, oy + 2), (ox + 9, oy + 4))
    d.gnd((ox + 9, oy + 4))
    j6 = d.part("Connector_Generic:Conn_01x02", "J6", "CAM TRIGGER", ox + 24, oy, footprint=XH2,
                ref_at=(-0.5, -1.6), val_at=(-0.5, 2.6))
    d.wire(u2.p(4), j6.p(1))
    d.wire(u2.p(3), (ox + 19, oy + 2), (ox + 19, oy + 1), j6.p(2))
    d.text("R17 overrides the Pi's boot-time pull-up on GPIO5, so the\n"
           "camera is not triggered while the Pi starts.\n"
           "J6.1 = collector (+), J6.2 = emitter (-).", (48, 86))

    # ---- mounting holes ---------------------------------------------------
    d.box(90, 88, 150, 96, "MOUNTING HOLES (M2.5, HAT pattern 58 x 49 mm)")
    for i in range(4):
        d.part("Mechanical:MountingHole", f"H{i + 1}", "M2.5", 98 + i * 12, 93.5,
               footprint="MountingHole:MountingHole_2.7mm_M2.5", in_bom=False,
               ref_at=(1.5, -0.5), val_at=(1.5, 0.5))
    return s


# --------------------------------------------------------------------------
# Sheet 4: stepper drivers
# --------------------------------------------------------------------------
def motors_sheet(proj, sid):
    s = Schematic(proj, "motors.kicad_sch", "Stepper drivers", 4, sheet_uuid=sid)
    d = Draw(s)

    def channel(ox, title, tag, u, caps, rtop, rv, rs_a, rs_b, jp1, jp2, jref, ms_default, addr_note):
        x, y = ox + 28, 50
        d.box(ox, 22, ox + 62, 82, title)
        tmc = d.part("Driver_Motor:TMC2209-LA", u, "TMC2209-LA", x, y,
                     fields=mpn("TMC2209-LA-T", "Analog Devices (Trinamic)"),
                     ref_at=(-5, -10.7), val_at=(-5, 10.7))
        c_vs1, c_vs2, c_bulk, c_vcp, c_cp, c_5v, c_vio, c_vref = caps

        # logic side
        d.glab(f"STEP_{tag}", tmc, 16, 2)
        d.glab(f"DIR_{tag}", tmc, 19, 2)
        d.pwr("GND", tmc, 13, 2)
        d.glab("TMC_UART", tmc, 14, 2)
        d.lab(f"MS1_{tag}", tmc, 9, 2)
        d.lab(f"MS2_{tag}", tmc, 10, 2)
        d.pwr("GND", tmc, 7, 2)
        d.glab("MOT_EN_N", tmc, 2, 2)
        d.pwr("GND", tmc, 20, 2)
        d.glab(f"DIAG_{tag}", tmc, 11, 2)
        d.nc(tmc.p(12))

        # supplies
        vs = y - 17
        d.wire(tmc.p(22), (x, vs), (x + 2, vs), (x + 7, vs), (x + 11, vs), (x + 15, vs), (x + 19, vs))
        d.dot((x + 2, vs), (x + 7, vs), (x + 11, vs), (x + 15, vs))
        cv = d.C(c_vcp, "100n", (x + 2, vs), "d", fields=spec("50V X7R"))
        d.wire(cv.p(2), tmc.p(6))
        for ref, cx in ((c_vs1, x + 7), (c_vs2, x + 11)):
            c = d.C(ref, "100n", (cx, vs), "d", fields=spec("50V X7R"))
            d.gnd(c.p(2))
        cb = d.CP(c_bulk, "100u 35V", (x + 15, vs), "d", "Capacitor_SMD:CP_Elec_6.3x7.7",
                  fields=spec("Aluminium electrolytic, low ESR, 105C"))
        d.gnd(cb.p(2))
        d.power("+12V", (x + 19, vs))

        vio = y - 14
        d.wire(tmc.p(15), (x - 1, vio), (x - 4, vio), (x - 8, vio))
        d.dot((x - 4, vio))
        d.power("+3V3", (x - 4, vio))
        ci = d.C(c_vio, "100n", (x - 8, vio), "d", fields=spec("50V X7R"))
        d.gnd(ci.p(2))
        d.pwr("GND", tmc, 3)
        d.nc(tmc.p(25))

        # 5VOUT and current reference
        v5 = y - 10.5
        p5 = tmc.p(8)
        d.wire(p5, (x + 7.5, p5[1]), (x + 7.5, v5), (x + 16, v5), (x + 21, v5))
        d.dot((x + 16, v5))
        d.label(f"5VOUT_{tag}", (x + 9, v5))
        rt = d.R(rtop, "10k", (x + 16, v5), "d")
        pot = d.part("Device:R_Potentiometer_Trim", rv, "10k", x + 16, y - 6, mirror="y",
                     footprint="Potentiometer_SMD:Potentiometer_Bourns_TC33X_Vertical",
                     fields=mpn("TC33X-2-103E", "Bourns"),
                     ref_at=(1, -0.6), val_at=(1, 0.6))
        assert rt.p(2) == pot.p(1), (rt.p(2), pot.p(1))
        d.gnd(pot.p(3))
        d.wire(tmc.p(17), (x + 12, y - 6), pot.p(2))
        d.dot((x + 12, y - 6))
        d.label(f"VREF_{tag}", (x + 7, y - 6))
        cr = d.C(c_vref, "100n", (x + 12, y - 6), "d", fields=spec("50V X7R"))
        d.gnd(cr.p(2))
        c5 = d.C(c_5v, "4.7u 16V", (x + 21, v5), "d", fp=C0805, fields=spec("16V X7R 0805"))
        d.gnd(c5.p(2))

        # charge pump
        cc = d.C(c_cp, "22n", (x + 8.5, y - 4), "d", fields=spec("50V X7R"),
                 ref_at=(0.9, -0.5), val_at=(0.9, 0.5))
        d.wire(tmc.p(4), cc.p(1))
        d.wire(tmc.p(5), (x + 7, y - 2), (x + 7, y - 1), cc.p(2))

        # motor connector
        j = d.part("Connector_Generic:Conn_01x04", jref, f"MOTOR {title.split()[0]}", x + 20, y + 2,
                   footprint=XH4, ref_at=(-0.5, -2.6), val_at=(-0.5, 3.6))
        d.wire(tmc.p(24), (x + 14, y), (x + 14, y + 1), j.p(1))
        d.wire(tmc.p(21), (x + 13, y + 1), (x + 13, y + 2), j.p(2))
        d.wire(tmc.p(26), j.p(3))
        d.wire(tmc.p(1), j.p(4))
        for name, pin in (("A1", 24), ("A2", 21), ("B1", 26), ("B2", 1)):
            p = tmc.p(pin)
            d.label(f"{tag}_{name}", (p[0] + 1, p[1]))

        # sense resistors
        d.wire(tmc.p(23), (x + 13, y + 6))
        ra = d.R(rs_a, "0R12", (x + 13, y + 6), "d", fp=R1206, fields=spec("0.12 Ohm 1% 1206, >= 0.5 W"))
        d.gnd(ra.p(2))
        d.wire(tmc.p(27), (x + 9, y + 7))
        rb = d.R(rs_b, "0R12", (x + 9, y + 7), "d", fp=R1206, fields=spec("0.12 Ohm 1% 1206, >= 0.5 W"))
        d.gnd(rb.p(2))

        # address / microstep jumpers
        bx, by = ox + 8, 70
        d.power("+3V3", (bx, by - 1))
        d.wire((bx, by - 1), (bx, by), (bx, by + 4))
        d.dot((bx, by))
        for i, (jp, bridged) in enumerate(((jp1, ms_default[0]), (jp2, ms_default[1]))):
            yy = by + 4 * i
            kind = "Bridged" if bridged else "Open"
            jmp = d.two(f"Jumper:SolderJumper_2_{kind}", jp, f"MS{i + 1}", (bx + 2, yy), "r", style="dio",
                        footprint=f"Jumper:SolderJumper-2_P1.3mm_{kind}_RoundedPad1.0x1.5mm",
                        in_bom=False)
            d.wire((bx, yy), jmp.p(1))
            d.wire(jmp.p(2), (bx + 7, yy))
            d.label(f"MS{i + 1}_{tag}", (bx + 7, yy))
        d.text(addr_note, (ox + 24, 67))

    channel(8, "ROTOR DRIVER", "R", "U3",
            ("C12", "C13", "C14", "C15", "C16", "C17", "C18", "C19"),
            "R19", "RV1", "R20", "R21", "JP1", "JP2", "J7", (True, True),
            "MS1 = MS2 = 3V3 (both bridged):\n"
            "  standalone 1/16 microsteps, UART address 3.\n"
            "MS pins have internal pull-downs.\n"
            "MS2 MS1:  00 = 1/8,  01 = 1/32,  10 = 1/64,  11 = 1/16")
    channel(78, "TABLE DRIVER", "T", "U4",
            ("C20", "C21", "C22", "C23", "C24", "C25", "C26", "C27"),
            "R22", "RV2", "R23", "R24", "JP3", "JP4", "J8", (False, False),
            "MS1 = MS2 = 0 (both open):\n"
            "  standalone 1/8 microsteps, UART address 0.\n"
            "Bridge a jumper to pull that pin to 3V3.\n"
            "The two drivers must keep different addresses.")

    d.text("Motor current (standalone, set with RV1 / RV2):   Irms = VREF / 2.5 V x 1.64 A   (0.12 Ohm sense resistors, VREF 0 ... 2.5 V)\n"
           "SPREAD = GND selects StealthChop, which StallGuard4 needs.  CLK = GND selects the internal oscillator.\n"
           "UART: both PDN_UART pins share TMC_UART.  With UART unused the line idles low through the Pi pull-down,\n"
           "which enables automatic standstill current reduction.\n"
           "Never plug or unplug a motor while the driver is powered.", (8, 86))
    return s


# --------------------------------------------------------------------------
# Sheet 5: light drivers
# --------------------------------------------------------------------------
def lights_sheet(proj, sid):
    s = Schematic(proj, "lights.kicad_sch", "Ring light current sinks", 5, sheet_uuid=sid)
    d = Draw(s)

    def tlv(ref, x, y, unit, **kw):
        return d.part(
            f"{LIB}:TLV9002", ref, "TLV9002", x, y, unit=unit,
            base=("Amplifier_Operational", "LM358"),
            base_props={"Value": "TLV9002", "Footprint": SOIC8,
                        "Datasheet": "https://www.ti.com/lit/ds/symlink/tlv9002.pdf",
                        "Description": "Dual rail-to-rail input/output op amp, 1 MHz, 1.8-5.5 V, SOIC-8"},
            footprint=SOIC8, fields=mpn("TLV9002IDR", "Texas Instruments"), **kw)

    # ---- PWM to DC reference -------------------------------------------
    def pwm_filter(ox, oy, grp, r1, r2, r3, c1, c2):
        d.box(ox - 8, oy - 6, ox + 30, oy + 8, f"GROUP {grp}: PWM TO DC REFERENCE")
        d.glabel(f"LIGHT_PWM_{grp}", (ox, oy), "l")
        ra = d.R(r1, "22k", (ox + 2, oy), "r", fields=spec("1%"))
        d.wire((ox, oy), ra.p(1))
        rb = d.R(r2, "47k", (ox + 10, oy), "r", fields=spec("1%"))
        d.wire(ra.p(2), (ox + 6, oy), rb.p(1))
        ca = d.C(c1, "1u", (ox + 6, oy), "d", fields=spec("16V X7R"))
        d.gnd(ca.p(2))
        d.wire(rb.p(2), (ox + 15, oy), (ox + 19, oy), (ox + 22, oy))
        cb = d.C(c2, "1u", (ox + 15, oy), "d", fields=spec("16V X7R"))
        d.gnd(cb.p(2))
        rc = d.R(r3, "22k", (ox + 19, oy), "d", fields=spec("1%"))
        d.gnd(rc.p(2))
        d.dot((ox + 6, oy), (ox + 15, oy), (ox + 19, oy))
        d.label(f"LIGHT_REF_{grp}", (ox + 22, oy))

    pwm_filter(18, 24, "A", "R25", "R26", "R27", "C28", "C29")
    pwm_filter(18, 42, "B", "R28", "R29", "R30", "C30", "C31")
    d.text("LIGHT_REF = duty x 3.3 V x 22k / (22k + 47k + 22k) = duty x 0.80 V\n"
           "RC poles at 7 Hz and 14 Hz: from 1 kHz PWM upwards the ripple\n"
           "on the reference, and so on the LED current, is below 0.05 %.\n"
           "Settling time after a brightness change: about 0.15 s.", (10.5, 52))

    # ---- current sinks --------------------------------------------------
    d.box(50, 12, 100, 90, "LINEAR CURRENT SINKS, 4 x 0 ... 78 mA")

    def sink(x, y, n, grp, uref, unit, q, rbase, rfb, rbias, rsense, ccomp):
        op = tlv(uref, x, y, unit, ref_at=(0.5, -2.6), val_at=(0.5, 2.6), hide_value=True)
        pin_p, pin_n, pin_o = (3, 2, 1) if unit == 1 else (5, 6, 7)
        d.lab(f"LIGHT_REF_{grp}", op, pin_p)
        out = op.p(pin_o)
        rb = d.R(rbase, "1k", (x + 5, y), "r")
        d.wire(out, (x + 4, y), rb.p(1))
        qn = d.part("Transistor_BJT:BCP56", q, "BCP56-16", x + 12, y,
                    footprint="Package_TO_SOT_SMD:SOT-223",
                    fields=mpn("BCP56-16", "Nexperia / onsemi"),
                    ref_at=(3, -0.6), val_at=(3, 0.6))
        d.wire(rb.p(2), qn.p(1))
        c2, c4 = qn.p(2), qn.p(4)
        d.wire(c2, (c2[0], y - 3), (c4[0], y - 3), (x + 17, y - 3))
        d.wire(c4, (c4[0], y - 3))
        d.dot((c4[0], y - 3))
        d.label(f"LED_K{n}", (x + 17, y - 3))
        e = qn.p(3)
        rs = d.R(rsense, "10R", (e[0], y + 4), "d", fp=R0805, fields=spec("1% 0805, sets 10 mV per mA"))
        d.wire(e, rs.p(1))
        d.gnd(rs.p(2))
        rf = d.R(rfb, "10k", (x + 10, y + 4), "l")
        d.wire(rs.p(1), rf.p(1))
        inn = op.p(pin_n)
        d.wire(rf.p(2), (x + 4, y + 4), (x - 4, y + 4), (x - 4, inn[1]), inn)
        cc = d.C(ccomp, "1n", (x + 4, y + 1), "d", fields=spec("50V C0G"))
        d.wire((x + 4, y), cc.p(1))
        d.dot((x + 4, y), (x + 4, y + 4), rs.p(1), (x - 4, inn[1]))
        rbi = d.R(rbias, "2.2M", (x - 8, inn[1]), "r")
        d.wire(rbi.p(2), (x - 4, inn[1]))
        d.glabel("5V_BUCK", (x - 8, inn[1]), "l")

    sink(66, 22, 1, "A", "U5", 1, "Q4", "R31", "R35", "R39", "R43", "C32")
    sink(66, 39, 2, "A", "U5", 2, "Q5", "R32", "R36", "R40", "R44", "C33")
    sink(66, 56, 3, "B", "U6", 1, "Q6", "R33", "R37", "R41", "R45", "C34")
    sink(66, 73, 4, "B", "U6", 2, "Q7", "R34", "R38", "R42", "R46", "C35")

    # ---- op-amp supply ----------------------------------------------------
    d.box(104, 12, 150, 34, "OP-AMP SUPPLY")
    for i, (uref, cref) in enumerate((("U5", "C36"), ("U6", "C37"))):
        px, py = 116 + 20 * i, 24
        u = tlv(uref, px, py, 3, ref_at=(0.5, -0.6), val_at=(0.5, 0.6))
        vp, vn = u.p(8), u.p(4)
        d.wire(vp, (vp[0], py - 5), (vp[0] + 5, py - 5))
        d.wire((vp[0] - 4, py - 5), (vp[0], py - 5))
        d.dot((vp[0], py - 5))
        d.glabel("5V_BUCK", (vp[0] - 4, py - 5), "l")
        c = d.C(cref, "100n", (vp[0] + 5, py - 5), "d", fields=spec("50V X7R"))
        d.gnd(c.p(2))
        d.wire(vn, (vn[0], py + 4))
        d.gnd((vn[0], py + 4))

    # ---- ring connectors --------------------------------------------------
    d.box(104, 38, 150, 66, "RING LIGHT CONNECTORS")
    jx, jy = 142, 47
    rail_y = jy - 1
    d.power("+12V", (jx - 32, rail_y - 1))
    f2 = d.two("Device:Polyfuse", "F2", "0.5A", (jx - 30, rail_y), "r",
               footprint="Fuse:Fuse_1812_4532Metric",
               fields=spec("PTC resettable fuse, 0.5 A hold, >= 24 V, 1812"))
    d.wire((jx - 32, rail_y - 1), (jx - 32, rail_y), f2.p(1))
    d.wire(f2.p(2), (jx - 24, rail_y), (jx - 8, rail_y))
    d.dot((jx - 24, rail_y))
    c38 = d.C("C38", "100n", (jx - 24, rail_y), "d", fields=spec("50V X7R"))
    d.gnd(c38.p(2))
    d.label("+12V_LED", (jx - 20, rail_y))
    for i, (ref, name, ka, kb) in enumerate((("J9", "RING 1", 1, 3), ("J10", "RING 2", 2, 4))):
        y = jy + 9 * i
        j = d.part("Connector_Generic:Conn_01x03", ref, name, jx, y, footprint=PH3,
                   fields=mpn("B3B-PH-K-S", "JST"), ref_at=(-0.5, -2.6), val_at=(-0.5, 2.6))
        d.wire((jx - 8, j.p(1)[1]), j.p(1))
        d.lab(f"LED_K{ka}", j, 2, 2)
        d.lab(f"LED_K{kb}", j, 3, 2)
    d.wire((jx - 8, rail_y), (jx - 8, jy + 8))
    d.dot((jx - 8, rail_y))

    d.text("I(LED) = (LIGHT_REF - 23 mV) / 10 Ohm, 0 ... 78 mA per string of three LEDs.\n"
           "The 2.2M resistors lift each inverting input by 23 mV so that op-amp\n"
           "offset cannot leave the LEDs glowing when the reference is 0 V.\n"
           "Dissipation per BCP56 at 78 mA: about 0.2 W (0.35 W worst case).\n"
           "J9 and J10 (JST PH): 1 = +12 V (fused), 2 and 3 = string cathodes.\n"
           "Each cable carries one string of group A and one of group B,\n"
           "so swapping the two cables changes nothing.", (104, 68))
    return s


# --------------------------------------------------------------------------
# Root sheet
# --------------------------------------------------------------------------
def build():
    proj = Project(NAME, uid(NAME, "root"), "Scanner HAT", "A", "2026-12-03",
                   company="DIY photogrammetry scanner")
    root = Schematic(proj, f"{NAME}.kicad_sch", "Overview", 1)
    d = Draw(root)
    d.text("SCANNER HAT FOR RASPBERRY Pi 4", (10, 12), size=4, bold=True)
    d.text("Motion and lighting board for an OpenScan-style photogrammetry scanner running OpenScan3.\n"
           "12 V in  ->  5 V / 5 A for the Pi,  2 x TMC2209 stepper drivers (UART + StallGuard),\n"
           "4 x analogue-dimmed LED current sinks for the ring light,  endstops,  isolated camera trigger.",
           (10, 18), size=1.8)
    sheets = [
        ("Power", "power.kicad_sch", power_sheet, "12 V input, protection,\n5 V buck, ideal diode, fan"),
        ("Raspberry Pi and I/O", "rpi.kicad_sch", rpi_sheet, "40-pin header, endstops,\nDIAG, UART, camera trigger"),
        ("Stepper drivers", "motors.kicad_sch", motors_sheet, "2 x TMC2209-LA,\nrotor and turntable"),
        ("Ring light", "lights.kicad_sch", lights_sheet, "PWM filters, 4 current sinks,\nring light connector"),
    ]
    out = {}
    for i, (name, fname, fn, blurb) in enumerate(sheets):
        x = 10 + i * 36
        sid = root.sheet(name, fname, x * 2.54, 34 * 2.54, 30 * 2.54, 14 * 2.54, page=i + 2)
        d.text(blurb, (x + 1.5, 37), size=1.5)
        out[fname] = fn(proj, sid).render()
    d.text("GPIO MAP (BCM numbering)", (10, 56), size=2.2, bold=True)
    cols = [
        ("MOTION",
         "GPIO27   STEP rotor\n"
         "GPIO23   DIR rotor\n"
         "GPIO16   STEP turntable\n"
         "GPIO6    DIR turntable\n"
         "GPIO22   enable, both drivers (active low)"),
        ("HOMING",
         "GPIO17   endstop rotor\n"
         "GPIO25   endstop turntable\n"
         "GPIO20   StallGuard DIAG rotor\n"
         "GPIO21   StallGuard DIAG turntable\n"
         "GPIO14   TXD, through 1k to the TMC UART line\n"
         "GPIO15   RXD, straight from the TMC UART line"),
        ("LIGHT AND CAMERA",
         "GPIO12   light group A (hardware PWM0)\n"
         "GPIO13   light group B (hardware PWM1)\n"
         "GPIO5    camera trigger (opto-isolated)"),
    ]
    for i, (head, body) in enumerate(cols):
        d.text(head, (10 + i * 44, 60), size=1.6, bold=True)
        d.text(body, (10 + i * 44, 63), size=1.6)
    d.text("REVISION A - schematic only.  Not yet built or tested; review before ordering boards.",
           (10, 82), size=1.8, bold=True)
    out[f"{NAME}.kicad_sch"] = root.render()
    return proj, out
