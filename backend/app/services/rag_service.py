import os
import threading
from pathlib import Path
import numpy as np
from sqlalchemy.orm import Session
from app.config import settings
from app.models.lab import Lab
from app.models.equipment import Equipment

#首次下载embedding模型时HuggingFace官网在国内常常连不通，
#环境变量没显式指定HF_ENDPOINT就默认走国内镜像hf-mirror.com
os.environ.setdefault("HF_ENDPOINT","https://hf-mirror.com")

KNOWLEDGE_DIR=Path(__file__).resolve().parent.parent/"knowledge"

def _lab_chunks(db:Session)->list[dict]:
    """每个实验室序列化成一条知识文本"""
    labs=db.query(Lab).order_by(Lab.id.asc()).all()
    chunks=[]
    for lab in labs:
        status="正常开放" if lab.status==1 else "已禁用"
        capacity=f"{lab.capacity}人" if lab.capacity else "未设置"
        chunks.append({
            "text":(f"实验室：{lab.name}。位置：{lab.location or '未填写'}。"
                    f"学生容量：{capacity}。状态：{status}。"),
            "source":f"实验室数据-{lab.name}"
        })
    return chunks

def _equipment_chunks(db:Session)->list[dict]:
    """每台设备序列化成一条知识文本，带上所属实验室名"""
    equipments=db.query(Equipment).order_by(Equipment.id.asc()).all()
    chunks=[]
    for equ in equipments:
        status="正常" if equ.status==1 else "停用"
        chunks.append({
            #实验室名放句首：embedding的语义权重前重后轻，
            #"某实验室有哪些设备"这类查询才能把该实验室的设备块都排进top5
            "text":(f"{equ.lab_name or '未知'}的设备：{equ.name}"
                    f"（型号：{equ.model or '无'}），"
                    f"数量：{equ.quantity}台，状态：{status}。"),
            "source":f"设备数据-{equ.name}"
        })
    return chunks

def _rules_chunks()->list[dict]:
    """预约规则文档按二级标题切块，标题前的总述部分单独成一块"""
    path=KNOWLEDGE_DIR/"reservation_rules.md"
    content=path.read_text(encoding="utf-8")
    chunks=[]
    preamble,_,rest=content.partition("\n## ")
    intro=preamble.strip()
    if intro:
        chunks.append({"text":intro,"source":"预约规则-总述"})
    section="## "+rest
    for block in section.split("\n## "):
        block=block.strip()
        if not block:
            continue
        title=block.split("\n",1)[0].lstrip("# ").strip()
        chunks.append({"text":block,"source":f"预约规则-{title}"})
    return chunks

def build_chunks(db:Session)->list[dict]:
    """知识库全部内容：数据库里的实验室/设备数据 + 手写的预约规则文档"""
    return _lab_chunks(db)+_equipment_chunks(db)+_rules_chunks()

class KnowledgeIndex:
    """内存向量索引：embedding归一化后，内积就等于余弦相似度，
    检索时对全部知识块打分，再按分数取前limit条（limit=min(5,结果总数)）"""
    def __init__(self,chunks:list[dict]):
        from sentence_transformers import SentenceTransformer
        self.chunks=chunks
        self.model=SentenceTransformer(settings.EMBEDDING_MODEL)
        self.embeddings=self.model.encode(
            [c["text"] for c in chunks],
            normalize_embeddings=True
        )

    def search(self,query:str,top_k:int=5)->list[dict]:
        query_vec=self.model.encode([query],normalize_embeddings=True)[0]
        scores=self.embeddings@query_vec
        order=np.argsort(-scores)
        limit=min(top_k,len(order))
        return [
            {
                "text":self.chunks[i]["text"],
                "source":self.chunks[i]["source"],
                "score":float(scores[i])
            }
            for i in order[:limit]
        ]

_index:KnowledgeIndex|None=None
_lock=threading.Lock()
#索引状态：not_loaded未建/loading建设中/ready可用/failed失败。
#预热任务和懒加载都走get_index，状态在这里统一维护，方便看日志排查
_status="not_loaded"
_error:str|None=None

def get_status()->dict:
    """当前索引状态，供日志排查用，以后要做status接口也直接复用"""
    return {"status":_status,"error":_error}

def get_index(db:Session)->KnowledgeIndex:
    """懒加载单例：第一次对话时才加载模型建索引，
    加锁防止并发请求重复建（加载模型很慢且吃内存）。
    启动预热任务也调用这里，两条路径由同一把锁保证只建一份索引：
    用户在预热完成前提问会等锁，预热建好后直接复用"""
    global _index,_status,_error
    if _index is None:
        with _lock:
            if _index is None:
                _status="loading"
                try:
                    _index=KnowledgeIndex(build_chunks(db))
                    _status="ready"
                except Exception as e:
                    #失败时_index保持None，下次提问进懒加载路径等于自动重试
                    _status="failed"
                    _error=str(e)
                    raise
    return _index
