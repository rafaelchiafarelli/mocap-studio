from typing import List, Literal, Optional, Tuple
from pydantic import BaseModel, Field


class CameraSpec(BaseModel):
    angle: Literal["EYE_LEVEL", "LOW_ANGLE", "HIGH_ANGLE", "DUTCH", "OVERHEAD"] = "EYE_LEVEL"
    lens_mm: int = Field(default=35, ge=12, le=200)
    movement: str = "STATIC"
    blender_pos: Tuple[float, float, float] = (0.0, -4.0, 1.6)
    blender_target: Tuple[float, float, float] = (0.0, 0.0, 1.5)


class CastInShot(BaseModel):
    character_id: str = Field(..., pattern=r"^char-[a-z]+-\d+$")
    wardrobe_id: Optional[str] = Field(default=None, pattern=r"^wardrobe-[a-z]+-\d+$")
    reference_image: Optional[str] = None
    action_prompt: str
    position_xyz: Tuple[float, float, float] = (0.0, 0.0, 0.0)


class ComfyPayload(BaseModel):
    positive_prompt: str
    negative_prompt: str = "blurry, deformed hands, extra limbs, watermark, text"
    seed: int = 42
    controlnet_depth_weight: float = Field(default=0.75, ge=0.0, le=1.5)
    ipadapter_weight: float = Field(default=0.80, ge=0.0, le=1.5)


class DialogueBubble(BaseModel):
    speaker_id: Optional[str] = None
    type: Literal["SPEECH", "THOUGHT", "CAPTION", "SFX"] = "SPEECH"
    text: str


class ComicPanelMeta(BaseModel):
    aspect_ratio: Literal["16:9", "4:3", "1:1", "2:3", "9:16"] = "16:9"
    dialogue: List[DialogueBubble] = []


class ShotSpec(BaseModel):
    shot_id: str = Field(..., pattern=r"^shot-sb-\d+$")
    source_annotation_id: Optional[str] = None
    framing: str
    camera: CameraSpec
    cast: List[CastInShot] = []
    props: List[str] = []
    comfyui_payload: ComfyPayload
    comic_panel: ComicPanelMeta


class SceneStoryboardContract(BaseModel):
    contract: Literal["mocap-storyboard/v1"] = "mocap-storyboard/v1"
    scene_number: str
    script_sha256: str
    set_id: Optional[str] = None
    shots: List[ShotSpec]
