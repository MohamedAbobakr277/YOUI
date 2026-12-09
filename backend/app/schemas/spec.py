from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

RequiredText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class BrandIdentity(BaseModel):
    vibe_keywords: list[str]
    visual_archetype: RequiredText
    tone_of_voice: RequiredText


class TargetAudience(BaseModel):
    primary_persona: RequiredText
    device_priority: RequiredText


class ColorTokens(BaseModel):
    background: str
    surface: str
    primary: str
    accent: str
    text_primary: str


class ColorPalette(BaseModel):
    mood: RequiredText
    theme_mode: RequiredText
    tokens: ColorTokens


class Typography(BaseModel):
    pairing_style: RequiredText
    heading_font: str
    body_font: str


class CallToAction(BaseModel):
    primary_cta_text: RequiredText
    cta_style: RequiredText
    placement_strategy: RequiredText


class SectionContent(BaseModel):
    title: str | None = None
    subtitle: str | None = None
    text: str | None = None


class Section(BaseModel):
    type: RequiredText
    content: SectionContent


class DesiredPage(BaseModel):
    name: RequiredText
    template: RequiredText
    layout_pattern: RequiredText
    sections: list[Section] = Field(min_length=1)


class DesignPillars(BaseModel):
    brand_identity: BrandIdentity
    target_audience: TargetAudience
    color_palette: ColorPalette
    typography: Typography
    call_to_action: CallToAction
    desired_pages: list[DesiredPage] = Field(min_length=1, max_length=3)


class DesignSpec(BaseModel):
    schema_version: str = "1.0"
    project_name: RequiredText
    industry: RequiredText
    pillars: DesignPillars
    components_and_microinteractions: list[str]
    assumed_fields: list[str] = Field(default_factory=list)
    user_insisted: list[str] = Field(default_factory=list)
    approval_status: Literal["pending", "user_approved"] = "pending"
    approved_at: datetime | None = None
