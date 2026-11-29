# Credits the model has to carry

Any film or file that uses bones or motion from this model carries these, per their licenses.

- **TotalSegmentator dataset** (CC BY 4.0): Wasserthal J. et al., "TotalSegmentator: Robust Segmentation of 104 Anatomic Structures in CT Images", Radiology: Artificial Intelligence, 2023. Dataset v2.0.1, https://zenodo.org/records/10047292. Altered: labels were meshed, split and fitted to our body.
- **BMF Toolkit** (zlib): Copyright (c) 2017 Manish Sreenivasa, Daniel Gonzalez Alvarado, Heidelberg University. Altered from the original: scaled and fitted to our body. Original meshes from the Visible Human Project's CT.
- **Full-body model** (MIT): Copyright (c) 2015 Stanford University. Rajagopal A. et al., IEEE TBME 63(10), 2016; Delp S. L. et al., IEEE TBME 54(11), 2007.
- **Walking data** (CC BY 4.0): Fukuchi C. A., Fukuchi R. K., Duarte M., "A public dataset of overground and treadmill walking kinematics and kinetics in healthy individuals", PeerJ 6:e4640, 2018.
- **MakeHuman base mesh and assets** (CC0, no credit required), built through MPFB (GPL-3.0+).
- **Sundress** (CC BY, MakeHuman Community asset), by WojackOWL: the long sundress of the SundressBundle (`MH/Sundress`, `.mhclo` for MakeHuman's hm08 base mesh, with its textures). Altered: fitted to our body, pushed off the skin, weighted to the rig and simulated as cloth (`investigations/rig-danca/dress_dance.py`).
- **Rigify** (GPL-2.0+, Blender's bundled add-on): the control rig generated from MPFB's metarig (`investigations/rig-danca/rig_controls.py`).
- **CMU Graphics Lab Motion Capture Database** (free for research and commercial use; CMU asks for this line): "The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217." BVH conversion by Bruce Hahne (cgspeed, 2010 release, "free to use worldwide for any purpose"), from the mirror github.com/una-dinosauria/cmu-mocap. Trial 16_16 (walk), retargeted to the MPFB rig (`investigations/rig-danca/caminhada_cmu.py`); the files are on `G:\mocap-studio-downloads\models\cmu_mocap\`.
