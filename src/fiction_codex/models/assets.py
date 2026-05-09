from pydantic import BaseModel, Field


class CharacterAsset(BaseModel):
    name: str
    role: str
    desire: str = ""
    fear: str = ""
