from pydantic import BaseModel,ConfigDict
from datetime import datetime

class ReservationCreateRequest(BaseModel):
    target_type:str                 #lab-预约实验室，equipment-预约设备
    lab_id:int
    equipment_id:int|None=None      #target_type为equipment时必填
    start_time:datetime
    end_time:datetime
    purpose:str|None=None

class ReservationResponse(BaseModel):
    id:int
    user_id:int
    user_name:str|None=None
    target_type:str
    lab_id:int
    lab_name:str|None=None
    equipment_id:int|None=None
    equipment_name:str|None=None
    start_time:datetime
    end_time:datetime
    purpose:str|None=None
    status:int
    create_time:datetime|None=None

    model_config=ConfigDict(from_attributes=True)
