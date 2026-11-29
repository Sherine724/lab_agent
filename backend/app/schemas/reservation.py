from pydantic import BaseModel,ConfigDict
from datetime import datetime

class ReservationCreateRequest(BaseModel):
    target_type:str                 #lab-预约实验室，equipment-预约设备
    lab_id:int
    equipment_id:int|None=None      #target_type为equipment时必填
    start_time:datetime
    end_time:datetime
    purpose:str|None=None

class ReservationUpdateRequest(BaseModel):
    """学生修改预约：只允许改时段和用途，改完重新进入待审核"""
    start_time:datetime
    end_time:datetime
    purpose:str|None=None

class ReservationReviewRequest(BaseModel):
    """管理员审核：approve=True通过，False驳回"""
    approve:bool
    review_comment:str|None=None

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
    review_comment:str|None=None
    create_time:datetime|None=None

    model_config=ConfigDict(from_attributes=True)
