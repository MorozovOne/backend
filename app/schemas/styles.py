from typing import List, Optional

from pydantic import BaseModel


class StylePresetRead(BaseModel):
    id: int
    key: Optional[str] = None
    name: str
    prompt_text: str

    class Config:
        orm_mode = True


class StyleCreate(BaseModel):
    name: str
    prompt_text: str


class StylesResponse(BaseModel):
    system: List[StylePresetRead]
    user: List[StylePresetRead]
