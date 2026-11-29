from pydantic import BaseModel,Field

class ChatMessage(BaseModel):
    role:str                #user / assistant
    content:str

class ChatRequest(BaseModel):
    message:str=Field(min_length=1,max_length=500)
    #前端保存的多轮历史，只取最近若干轮，防止上下文超长
    history:list[ChatMessage]=Field(default_factory=list,max_length=20)
