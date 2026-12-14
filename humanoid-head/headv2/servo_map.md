# Head_v2 servo map (provisional, from local files: code + reference OBJ)

Coordinates are in mm, in the frame of the reference OBJ (Onshape export). x is left/right, y is front/back (−y = face), z is up. They are approximate centres of the servo bodies.
**Reconcile against the editable Onshape assembly once it is bought (Patreon).**

| Region | Code channel (board/pin) | Physical servo in assembly | Location (x, y, z) | Notes |
|---|---|---|---|---|
| Eyes | LR (eyes Pico, GP8) | SG90 | (0, −63, −2) | eye pan, central |
| Eyes | UD (GP9) | SG90 | (−1, −23, −4) | eye tilt, central |
| Lids | TL/TR/BL/BR (GP13/11/12/10) | 4× SG90 | (±43, 2, 0), (±43, −23, −5) | upper/lower lids per side. Code couples lids to UD |
| Brows | LO, LI, RI, RO (brow Pico, GP8/9/13/12) | 4× MG90S | (−29, −57, 44), (−48, −22, 45) + mirror | **only the left pair is in the reference OBJ**, so the right pair is assumed by symmetry |
| Mouth | LUL/LUR (mouth Pico, GP6/7) | 2× MG90S | (±18, −47, −34) | upper lip |
| Mouth | CUL/CUR (GP10/11) | 2× MG90S | (±28, −19, −39) | upper mouth corners |
| Mouth | CLL/CLR (GP12/13) | 2× MG90S | (±25, −24, −67) | lower mouth corners |
| Mouth | LLL/LLR (GP8/9) | 2× MG90S | (±18, −38, −97) | lower lip. Note the code gives LLL a 10–170° range, vs 80–100° for the others |
| Mouth | TON (GP14) | MG90S | (1, −12, −88) | tongue (central, low) [I] |
| Jaw | JL/JR (GP4/5) | MG996R (+?) | about (46, −2, −41) | two jaw channels but only one MG996R found. [?] Second jaw servo, or two channels driving one horn/linkage |
| Spare | EXA (GP15) | — | — | not found in the assembly. Assumed spare or extra |

**Physical total (provisional):** 6 × SG90, 13 × MG90S, 1 × MG996R = **20 servos**, and 22 code channels (EXA spare, and the second jaw channel is unresolved).

Controllers in stock form:
- 3 × Raspberry Pi Pico: eyes, brows, and mouth master.
- Mode is signalled master→slaves on GP16/17 (labelled SDA/SCL but used as plain digital lines) and GP18/19.
