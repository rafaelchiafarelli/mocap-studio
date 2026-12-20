# poses-corpo — pose shapes and a pose library for the body

**What:** one value blends a whole body pose (the VAVE6412's *pose shape*): breathing, shoulders up, slump, contrapposto, lean, turn of the head and eyes; and a library of named poses as sets of control values, like the hands' `maos_poses.json` (corpo-molas `limites-torcao` task 3). Every pose stays inside corpo-molas' joint limits (task 2).

**Depends on:** corpo-molas `limites-torcao` tasks 2 and 3.

**Tasks (outlined):**
1. pose shapes on `HM_controles` (custom properties driving the controls), listed in the character map
2. the body pose library, side by side for Rafael on both bodies
3. a check: no library pose and no pose shape value in its range crosses a joint limit
