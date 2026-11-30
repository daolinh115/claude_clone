from pydantic import BaseModel, Field

class ModelConfig(BaseModel):
    pass

class Config(BaseModel):
    model: ModelConfig = Field(default_factory=ModelConfig)