"""Husk-based head v3 - master layout (all mm). Every part references these numbers.

Frame: origin midway between the eye centres; x = to the head's left (+), y = forward (+), z = up (+).
Sources: reference_material/Sketches.png ("HUSK MK.2 PROTOTYPE V.1", scale 1:2) - dimensions read directly or
scaled at 0.3653 mm/px (displayed) / 0.2537 mm/px (original pixels); husk_cad.mp4; screen recording of the build.
Values marked (drawing) are dimensioned on the sheet; (scaled) are measured off it and can be refined.
"""

# envelope of the mechanical skeleton (drawing)
WIDTH = 163.21           # x
HEIGHT = 221.88          # z
DEPTH = 194.71           # y
TOP_Z = 93.5             # above the eye line (scaled)
BOTTOM_Z = -128.3        # below the eye line (scaled)
FRONT_Y = 30.0           # front-most skeleton point ahead of the eye centres (scaled, refine)
BACK_Y = FRONT_Y - DEPTH

# eyes (drawing: B-B section)
EYE_SPACING = 74.91      # centre to centre
EYE_R = 15.5             # eyeball radius (v4: R15.5 = 18.6 mm real, 1.1x human at our scale; was R20)
IRIS_R = 13.6            # v4: pupil recess = IRIS_R/2 = 6.8 -> iris 16.3 mm real (headshots: 0.18 IPD)
EYE_L = (+EYE_SPACING / 2, 0.0, 0.0)
EYE_R_POS = (-EYE_SPACING / 2, 0.0, 0.0)
EYE_SERVO_SPACING = 78.3 # eye-servo bank width (drawing)
BROW_ABOVE_EYE = 22.15   # brow pivot above the eye line (drawing)

# jaw: one lateral hinge axis, two hinges (servo side = round horn, other side = idler pin + bushing),
# one standard servo (MG996R class: 40.7 x 19.7 x 42.9, lying on its side, shaft along x) - direct drive.
JAW_AXIS = (0.0, -62.0, -62.0)   # hinge axis point (scaled from the side view horn disc)
JAW_LENGTH = 77.76               # jaw assembly depth, front of chin block to rear (drawing, A-A)
JAW_OPEN_DEG = (0.0, 22.0)       # closed .. fully open (design choice)
CHIN = (0.0, 12.0, -125.0)       # chin front-bottom (scaled)

# mouth corners: per side a two-servo five-bar (upper + lower curved arms meeting at the corner pivot)
MOUTH_CORNER_LINK = 47.12        # corner pivot to lower arm's servo horn (drawing)
MOUTH_SERVO_DROP = 35.5          # vertical spacing upper horn axis -> lower horn axis (drawing)

# brow / upper face links (drawing, side + A-A)
BROW_LINKS = (39.47, 31.58, 46.35, 32.27)
SERVO_BANK_HEIGHT = 41.45        # rear eye-servo stack height (drawing)

# hardware standard (husk hinge standard): M2 screws in printed holes + brass tube bushings
PIVOT_SCREW = 'M2'
HOLE_D = 2.1                     # drawing detail C: phi 2.1 (M2 clearance)
BUSHING_D = 3.15                 # drawing detail C: phi 3.15 (brass tube OD 3)
PIVOT_PITCH_MIN = 7.4            # detail C: pivot-to-pivot on small links
MICRO_SERVO = (23.0, 12.2, 29.0) # SG90/MG90S body
STD_SERVO = (40.7, 19.7, 42.9)   # MG996R body

# --- jaw four-bar (from reference_material/SaveClip..PZX..mp4: the jaw hangs from a rear swing link and is
# driven by a servo crank; synthesised by jaw_synth.py; side plane (y, z), mirrored left/right) ---
JAW_SERVO_SHAFT = (-62.0, -62.0)     # S: MG996R shaft on the skull (lateral axis)
JAW_CRANK_PIN = (-64.4, -71.7)       # A0: crank -> jaw pin, closed (crank r = 10)
JAW_LINK_JAW_PIN = (-74.8, -78.2)    # B0: swing link -> jaw pin, closed
JAW_LINK_SKULL_PIN = (-88.1, -54.2)  # R: swing link -> skull pin (link L = 27.4)
JAW_SERVO_TRAVEL = (0.0, 65.0)       # deg -> jaw 0 .. 20 deg, chin drops 19 mm, condyle slides 8.6 mm forward
