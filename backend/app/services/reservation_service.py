from datetime import datetime
from sqlalchemy.orm import Session
from app.models.user import User
from app.models.lab import Lab
from app.models.equipment import Equipment
from app.models.reservation import Reservation
from app.schemas.lab import LabResponse
from app.schemas.equipment import EquipmentResponse
from app.schemas.reservation import (
    ReservationCreateRequest,
    ReservationUpdateRequest,
    ReservationReviewRequest,
    ReservationResponse
)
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
        end_time:datetime,
        exclude_id:int|None=None
)->int:
    """统计同一预约对象在[start_time,end_time)内已有的有效预约数。
    两个时间段重叠的判定条件：对方开始时间<我的结束时间 且 对方结束时间>我的开始时间。
    待审核(1)和已通过(2)都占名额：如果只算已通过的，
    同一时段可以无限提交待审核单，管理员通过时才发现冲突就晚了。
    exclude_id用于修改/审核时把自己排除掉，不然自己会和自己冲突"""
    query=db.query(Reservation).filter(
        Reservation.status.in_([1,2]),
        Reservation.target_type==target_type,
        Reservation.lab_id==lab_id,
        Reservation.start_time<end_time,
        Reservation.end_time>start_time
    )
    if target_type=="equipment":
        query=query.filter(Reservation.equipment_id==equipment_id)
    if exclude_id is not None:
        query=query.filter(Reservation.id!=exclude_id)
    return query.count()

def _get_time_limit(db:Session,reservation:Reservation)->int:
    """预约对象的时段容量上限：设备=数量，实验室=学生容量(未设置按1)"""
    if reservation.target_type=="equipment":
        equipment=db.query(Equipment).filter(Equipment.id==reservation.equipment_id).first()
        return (equipment.quantity if equipment else 1) or 1
    lab=db.query(Lab).filter(Lab.id==reservation.lab_id).first()
    return (lab.capacity if lab else 1) or 1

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
    """取消预约：只能取消自己的、未开始的、待审核或已通过的预约"""
    reservation=db.query(Reservation).filter(Reservation.id==reservation_id).first()
    if not reservation:
        raise BusinessException(message="预约记录不存在")
    if reservation.user_id!=user_id:
        raise BusinessException(message="不能取消别人的预约",code=403)
    if reservation.status==0:
        raise BusinessException(message="该预约已经取消过了")
    if reservation.status==3:
        raise BusinessException(message="已被拒绝的预约无需取消")
    if reservation.start_time<=datetime.now():
        raise BusinessException(message="预约已经开始，无法取消")
    reservation.status=0
    db.commit()

def update_reservation(db:Session,user:User,reservation_id:int,data:ReservationUpdateRequest):
    """学生修改预约：只能改自己的、未开始的、待审核或已通过的预约；
    修改后重新回到待审核，因为时段变了需要管理员重新把关"""
    reservation=db.query(Reservation).filter(Reservation.id==reservation_id).first()
    if not reservation:
        raise BusinessException(message="预约记录不存在")
    if reservation.user_id!=user.id:
        raise BusinessException(message="不能修改别人的预约",code=403)
    if reservation.status not in (1,2):
        raise BusinessException(message="已取消或已被拒绝的预约不能修改")
    if reservation.start_time<=datetime.now():
        raise BusinessException(message="预约已经开始，无法修改")
    if data.end_time<=data.start_time:
        raise BusinessException(message="结束时间必须晚于开始时间")
    if data.start_time<datetime.now():
        raise BusinessException(message="开始时间不能早于当前时间")
    #新时段仍要做容量校验，exclude_id把自己排除，否则自己会和自己冲突
    overlap=_count_overlap(
        db,
        target_type=reservation.target_type,
        lab_id=reservation.lab_id,
        equipment_id=reservation.equipment_id,
        start_time=data.start_time,
        end_time=data.end_time,
        exclude_id=reservation.id
    )
    if overlap>=_get_time_limit(db,reservation):
        raise BusinessException(message="该时间段的预约名额已满，请换个时间段")
    reservation.start_time=data.start_time
    reservation.end_time=data.end_time
    reservation.purpose=data.purpose
    reservation.status=1
    #上一轮的审核意见已经不适用于新时段，清空
    reservation.review_comment=None
    db.commit()
    db.refresh(reservation)
    return ReservationResponse.model_validate(reservation)

def delete_reservation(db:Session,user_id:int,reservation_id:int):
    """学生删除预约：只能删自己的，物理删除记录"""
    reservation=db.query(Reservation).filter(Reservation.id==reservation_id).first()
    if not reservation:
        raise BusinessException(message="预约记录不存在")
    if reservation.user_id!=user_id:
        raise BusinessException(message="不能删除别人的预约",code=403)
    db.delete(reservation)
    db.commit()

def get_admin_reservation_page(
        db:Session,
        page:int,
        page_size:int,
        status:int|None=None,
        target_type:str|None=None
):
    """管理端：预约审核分页列表，可按状态和预约类型过滤"""
    query=db.query(Reservation)
    if status is not None:
        query=query.filter(Reservation.status==status)
    if target_type:
        query=query.filter(Reservation.target_type==target_type)
    total=query.count()
    items=(
        query.order_by(Reservation.create_time.desc())
        .offset((page-1)*page_size)
        .limit(page_size)
        .all()
    )
    return PageResponse(
        list=[ReservationResponse.model_validate(item) for item in items],
        total=total
    )

def review_reservation(db:Session,reservation_id:int,data:ReservationReviewRequest):
    """管理员审核：只能审待审核状态的预约；通过时要再次校验容量，
    因为提交后到审核前，同时段的名额可能已经被别的预约占掉"""
    reservation=db.query(Reservation).filter(Reservation.id==reservation_id).first()
    if not reservation:
        raise BusinessException(message="预约记录不存在")
    if reservation.status!=1:
        raise BusinessException(message="只有待审核的预约才能审核")
    if data.approve:
        overlap=_count_overlap(
            db,
            target_type=reservation.target_type,
            lab_id=reservation.lab_id,
            equipment_id=reservation.equipment_id,
            start_time=reservation.start_time,
            end_time=reservation.end_time,
            exclude_id=reservation.id
        )
        if overlap>=_get_time_limit(db,reservation):
            raise BusinessException(message="该时间段的预约名额已满，无法通过，请驳回此预约")
        reservation.status=2
    else:
        reservation.status=3
    reservation.review_comment=data.review_comment
    db.commit()
    db.refresh(reservation)
    return ReservationResponse.model_validate(reservation)

def auto_cancel_expired(db:Session)->int:
    """自动取消过期的待审核申请：整个预约时段都已过去还没人审核，
    不可能再通过使用，却一直占着名额，由后台定时任务扫描释放。
    过期条件是end_time<now而不是start_time<now：
    开始时间过了但还没结束的申请，管理员补审通过后学生仍可使用。
    只处理待审核(1)，已通过(2)的过期预约是有效历史记录，不动。
    返回本次取消的条数"""
    expired=(
        db.query(Reservation)
        .filter(Reservation.status==1,Reservation.end_time<datetime.now())
        .all()
    )
    for reservation in expired:
        reservation.status=0
        reservation.review_comment="待审核申请已过期，系统自动取消"
    if expired:
        db.commit()
    return len(expired)
