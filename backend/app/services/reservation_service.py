from datetime import datetime
from sqlalchemy.orm import Session
from app.models.user import User
from app.models.lab import Lab
from app.models.equipment import Equipment
from app.models.reservation import Reservation
from app.schemas.lab import LabResponse
from app.schemas.equipment import EquipmentResponse
from app.schemas.reservation import ReservationCreateRequest,ReservationResponse
from app.common.exceptions import BusinessException
from app.common.response import PageResponse

def get_bookable_lab_page(
        db:Session,
        page:int,
        page_size:int,
        keywords:str|None=None
):
    """学生端：分页查可预约的实验室，只返回状态正常的"""
    query=db.query(Lab).filter(Lab.status==1)
    if keywords:
        query=query.filter(Lab.name.ilike(f"%{keywords}%"))
    total=query.count()
    items=(
        query.order_by(Lab.id.asc())
        .offset((page-1)*page_size)
        .limit(page_size)
        .all()
    )
    return PageResponse(
        list=[LabResponse.model_validate(item) for item in items],
        total=total
    )

def get_lab_detail(db:Session,lab_id:int):
    """学生端：实验室详情+该实验室下状态正常的设备列表"""
    lab=db.query(Lab).filter(Lab.id==lab_id,Lab.status==1).first()
    if not lab:
        raise BusinessException(message="实验室不存在或已被禁用")
    equipments=(
        db.query(Equipment)
        .filter(Equipment.lab_id==lab_id,Equipment.status==1)
        .order_by(Equipment.id.asc())
        .all()
    )
    return {
        "lab":LabResponse.model_validate(lab),
        "equipments":[EquipmentResponse.model_validate(item) for item in equipments]
    }

def _count_overlap(
        db:Session,
        target_type:str,
        lab_id:int,
        equipment_id:int|None,
        start_time:datetime,
        end_time:datetime
)->int:
    """统计同一预约对象在[start_time,end_time)内已有的有效预约数。
    两个时间段重叠的判定条件：对方开始时间<我的结束时间 且 对方结束时间>我的开始时间"""
    query=db.query(Reservation).filter(
        Reservation.status==1,
        Reservation.target_type==target_type,
        Reservation.lab_id==lab_id,
        Reservation.start_time<end_time,
        Reservation.end_time>start_time
    )
    if target_type=="equipment":
        query=query.filter(Reservation.equipment_id==equipment_id)
    return query.count()

def create_reservation(db:Session,user:User,data:ReservationCreateRequest):
    """学生创建预约：先做基础校验，再做时段容量校验"""
    if data.target_type not in ("lab","equipment"):
        raise BusinessException(message="预约类型只能是lab或equipment")
    if data.end_time<=data.start_time:
        raise BusinessException(message="结束时间必须晚于开始时间")
    if data.start_time<datetime.now():
        raise BusinessException(message="开始时间不能早于当前时间")

    lab=db.query(Lab).filter(Lab.id==data.lab_id,Lab.status==1).first()
    if not lab:
        raise BusinessException(message="实验室不存在或已被禁用")

    equipment=None
    if data.target_type=="equipment":
        if not data.equipment_id:
            raise BusinessException(message="预约设备时必须指定设备ID")
        #设备必须真实属于这个实验室，防止前端传错lab_id导致数据对不上
        equipment=(
            db.query(Equipment)
            .filter(Equipment.id==data.equipment_id,
                    Equipment.lab_id==data.lab_id,
                    Equipment.status==1)
            .first()
        )
        if not equipment:
            raise BusinessException(message="设备不存在或已被禁用")

    #容量校验：同一时段重叠的有效预约数不能达到上限
    #实验室上限=学生容量(未设置按1)，设备上限=设备数量
    overlap=_count_overlap(
        db,
        target_type=data.target_type,
        lab_id=data.lab_id,
        equipment_id=data.equipment_id if data.target_type=="equipment" else None,
        start_time=data.start_time,
        end_time=data.end_time
    )
    limit=(equipment.quantity if equipment else (lab.capacity or 1)) or 1
    if overlap>=limit:
        raise BusinessException(message="该时间段的预约名额已满，请换个时间段")

    reservation=Reservation(
        user_id=user.id,
        target_type=data.target_type,
        lab_id=data.lab_id,
        equipment_id=data.equipment_id if data.target_type=="equipment" else None,
        start_time=data.start_time,
        end_time=data.end_time,
        purpose=data.purpose,
        status=1
    )
    db.add(reservation)
    db.commit()
    db.refresh(reservation)
    return ReservationResponse.model_validate(reservation)

def get_my_reservation_page(
        db:Session,
        user_id:int,
        page:int,
        page_size:int,
        status:int|None=None
):
    """我的预约：按开始时间倒序，可按状态过滤"""
    query=db.query(Reservation).filter(Reservation.user_id==user_id)
    if status is not None:
        query=query.filter(Reservation.status==status)
    total=query.count()
    items=(
        query.order_by(Reservation.start_time.desc())
        .offset((page-1)*page_size)
        .limit(page_size)
        .all()
    )
    return PageResponse(
        list=[ReservationResponse.model_validate(item) for item in items],
        total=total
    )

def cancel_reservation(db:Session,user_id:int,reservation_id:int):
    """取消预约：只能取消自己的、未开始的、状态正常的预约"""
    reservation=db.query(Reservation).filter(Reservation.id==reservation_id).first()
    if not reservation:
        raise BusinessException(message="预约记录不存在")
    if reservation.user_id!=user_id:
        raise BusinessException(message="不能取消别人的预约",code=403)
    if reservation.status!=1:
        raise BusinessException(message="该预约已经取消过了")
    if reservation.start_time<=datetime.now():
        raise BusinessException(message="预约已经开始，无法取消")
    reservation.status=0
    db.commit()
