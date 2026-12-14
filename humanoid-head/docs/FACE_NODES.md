# Face-plate node standard (HeadV3)

Every point where a face plate (designed later in Blender) mounts on the skeleton is one standard hex node. Source of truth: `FACE_NODE` and `face_node()` in `headv3/rig.py`.

## Node (on the skeleton, printed with its part)
| Feature | Size |
|---|---|
| Outer hex | 9.0 mm across flats (10.39 mm across corners) |
| Node thickness | 5.0 mm, from the back face to the front face along the node normal |
| Inset pocket (front face) | Hex, 6.5 mm across flats, 1.0 mm deep, same orientation as the outer hex |
| Insert hole | Ø4.0 mm through the node and 1.5 mm into whatever is behind it |
| Insert | M3 short heat-set insert, 3–4 mm long, pressed in from the pocket floor (4.0 mm of material below it) |

## Face plate side (to design in Blender)
- **Locating boss:** one hex boss per node, 6.2 mm across flats, 0.8 mm tall (0.15 mm clearance per side in the 6.5 mm pocket, 0.2 mm gap at the pocket floor). Align its corners with `hex_vertex_dir`.
- **Screw hole:** Ø3.4 mm clearance through the boss centre for an M3 screw into the insert. Add a counterbore on the outer face if you want the head flush.
- **Seat:** the plate's back face sits on the node's front-face rim (the ring between the 9.0 and 6.5 mm hexes) at `front_centre`.

## Node table
`headv3/out/face_nodes.json` lists every node in mm at the rest pose (regenerate with `python3 rig.py nodes`):
- `part`
- `static`: true for the skull-fixed cheek nodes (the grey frame's own hexes become this standard next)
- `front_centre`: centre of the front face, where the plate's boss seats
- `normal`: outward
- `hex_vertex_dir`: direction from the centre to one hex corner

There are 29 nodes (positions in real mm, rest pose, after the 1.2× scale):

| Area | Nodes | Parts |
|---|---|---|
| Cheeks (static) | 2 | Cheek_L/R: one node under the outer eye corner |
| Lower cheeks | 2 | GumUpper_L/R: on the upper gum arm, 45% down from its top, under the smile lines |
| Lips | 6 | LipUpLever ×3, LipCLever ×3 (the centre lower-lip node is 2.5 mm below the bar) |
| Brows | 6 | BrowCSlider ×2, BrowSlider_L/R, Eyebrow_L/R peak |
| Smile lines | 4 | SmileUp_L/R, SmileLow_L/R (free lower ends) |
| Gums | 2 | Gum_L/R (inner face) |
| Nose | 2 | NoseBridge (30% down from the top hinge), NoseTip (front face of the L) |
| Chin | 1 | Jaw (front) |
| Jaw sides | 2 | Jaw outer side walls (±54.6, −14.4, −138): mandible body, halfway chin → jaw angle; normal ±x; rides with the jaw |
| Side cheeks | 2 | SmileArm_L/R outer face (±74.7, −11.9, −78.2): below the cheekbone node, behind the lower-cheek node; normal ±x; rises with the smile |

Moving parts carry their nodes with them, so each plate follows its part. Plates on different parts need clearance between them for the motion.
