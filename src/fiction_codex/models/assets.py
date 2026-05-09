from pydantic import BaseModel, ConfigDict


class CharacterAsset(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    role: str
    desire: str = ""
    fear: str = ""
