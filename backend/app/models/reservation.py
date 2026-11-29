from app.database import Base
from app.models.user import User
from app.models.lab import Lab
from app.models.equipment import Equipment
from sqlalchemy.orm import Mapped,mapped_column,relationship
from sqlalchemy import String,ForeignKey,DateTime
from datetime import datetime

class Reservation(Base):
    __tablename__="reservations"
    __table_args__={"comment":"预约记录表（实验室和设备共用一张表）"}
    user_id:Mapped[int]=mapped_column(ForeignKey("users.id"),comment="预约人ID",nullable=False)
    #target_type区分这条记录预约的是"整个实验室"还是"实验室里的某台设备"，
    #共用一张表可以避免建两张结构几乎一样的表，查询"我的预约"时也只需查一次
    target_type:Mapped[str]=mapped_column(String(20),comment="预约对象类型：lab-实验室，equipment-设备",nullable=False)
    lab_id:Mapped[int]=mapped_column(ForeignKey("labs.id"),comment="实验室ID",nullable=False)
    #预约整个实验室时equipment_id为空；预约设备时两个外键都有值
    equipment_id:Mapped[int|None]=mapped_column(ForeignKey("equipments.id"),comment="设备ID，预约实验室时为空")
    start_time:Mapped[datetime]=mapped_column(DateTime,comment="预约开始时间",nullable=False)
    end_time:Mapped[datetime]=mapped_column(DateTime,comment="预约结束时间",nullable=False)
    purpose:Mapped[str|None]=mapped_column(String(200),comment="预约用途")
    status:Mapped[int]=mapped_column(default=1,comment="状态：0-已取消，1-待审核，2-已通过，3-已拒绝")
    review_comment:Mapped[str|None]=mapped_column(String(200),comment="审核意见（管理员通过/驳回时填写）")

    user:Mapped["User"]=relationship()
    lab:Mapped["Lab"]=relationship()
    equipment:Mapped["Equipment"]=relationship()

    #下面三个计算属性和Equipment.lab_name思路一致：
    #给Pydantic响应模型用，让"我的预约"接口直接返回名称，前端不用再查一遍
    @property
    def user_name(self)->str|None:
        return self.user.name if self.user else None

    @property
    def lab_name(self)->str|None:
        return self.lab.name if self.lab else None

    @property
    def equipment_name(self)->str|None:
        return self.equipment.name if self.equipment else None
