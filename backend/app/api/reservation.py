from fastapi import APIRouter,Depends
from app.models.user import User
from app.common.response import Response
from app.schemas.reservation import ReservationCreateRequest
from app.dependencies.auth import get_current_user
from app.services import reservation_service
from sqlalchemy.orm import Session
from app.database import get_db

router=APIRouter(prefix="/reservation",tags=["学生端预约"])

#注意：/lab/page必须定义在/lab/{lab_id}之前，
#否则"page"会被当成lab_id去匹配，报参数校验错误
@router.get("/lab/page")
def get_bookable_lab_page(
    page:int=1,
    page_size:int=12,
    keywords:str|None=None,
    current_user:User=Depends(get_current_user),
    db:Session=Depends(get_db)):
    """学生端：分页查可预约的实验室列表"""
    res=reservation_service.get_bookable_lab_page(db,page,page_size,keywords)
    return Response.success(data=res)

@router.get("/lab/{lab_id}")
def get_lab_detail(
    lab_id:int,
    current_user:User=Depends(get_current_user),
    db:Session=Depends(get_db)):
    """学生端：实验室详情+该实验室下的设备列表"""
    res=reservation_service.get_lab_detail(db,lab_id)
    return Response.success(data=res)

@router.post("")
def create_reservation(
    data:ReservationCreateRequest,
    current_user:User=Depends(get_current_user),
    db:Session=Depends(get_db)):
    """学生端：创建实验室/设备预约"""
    res=reservation_service.create_reservation(db,current_user,data)
    return Response.success(message="预约成功",data=res)

@router.get("/my")
def get_my_reservation_page(
    page:int=1,
    page_size:int=10,
    status:int|None=None,
    current_user:User=Depends(get_current_user),
    db:Session=Depends(get_db)):
    """学生端：我的预约列表"""
    res=reservation_service.get_my_reservation_page(db,current_user.id,page,page_size,status)
    return Response.success(data=res)

@router.put("/{reservation_id}/cancel")
def cancel_reservation(
    reservation_id:int,
    current_user:User=Depends(get_current_user),
    db:Session=Depends(get_db)):
    """学生端：取消自己的预约"""
    reservation_service.cancel_reservation(db,current_user.id,reservation_id)
    return Response.success(message="取消预约成功")
