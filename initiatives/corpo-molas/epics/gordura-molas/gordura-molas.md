# gordura-molas — fat read from MPFB, and every soft bone on a damped spring

**Fat from MPFB:** MPFB has no fat layer, but it has the `weight` and `muscle` macros and region targets. Per vertex, the distance between the body and the same body with the weight macro at its minimum (all else equal) is a fat thickness in mm; the muscle macro gives a muscle map the same way. The maps set each soft bone's mass, stiffness and damping, so more fat means heavier and softer, with no tuning per character.

**Springs:** `investigations/rig-danca/breast_spring.py` (a damped spring driven by the parent's acceleration, baked) made general for any bone, its values per region in one file.

**Tasks (outlined; scoped after musculos' verdict):**
1. fat and muscle maps from the MPFB parameters of each body (needs each body's macros: Cibele's are in `caminhada_cmu.py`, Carla's in `novo_mpfb.py`)
2. the general spring solver (breast first, to match today's result)
3. fat bones: belly, flanks, glutes, inner thigh, back of the arm, breasts, chin, back
4. spring values from the maps; muscle bones' jiggle children
