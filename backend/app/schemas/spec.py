from pydantic import BaseModel


class BrandIdentity(BaseModel):
    vibe_keywords: list[str]
    visual_archetype: str
    tone_of_voice: str


class TargetAudience(BaseModel):
    primary_persona: str
    device_priority: str


class ColorTokens(BaseModel):
    background: str
    surface: str
    primary: str
    accent: str
    text_primary: str


class ColorPalette(BaseModel):
    mood: str
    theme_mode: str
    tokens: ColorTokens


class Typography(BaseModel):
    pairing_style: str
    heading_font: str
    body_font: str


class CallToAction(BaseModel):
    primary_cta_text: str
    cta_style: str
    placement_strategy: str


class DesiredPage(BaseModel):
    name: str
    sections: list[str]


class DesignPillars(BaseModel):
    brand_identity: BrandIdentity
    target_audience: TargetAudience
    color_palette: ColorPalette
    typography: Typography
    call_to_action: CallToAction
    desired_pages: list[DesiredPage]


class DesignSpec(BaseModel):
    schema_version: str = "1.0"
    project_name: str
    industry: str
    pillars: DesignPillars
    components_and_microinteractions: list[str]
