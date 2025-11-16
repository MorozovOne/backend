from pydantic import BaseModel


class VFXPresetRead(BaseModel):
    id: int
    key: str
    name: str
    prompt_text: str

    class Config:
        orm_mode = True
