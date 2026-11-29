import json
from contextlib import contextmanager
from datetime import datetime

from langchain_core.messages import AIMessage,AIMessageChunk,HumanMessage,SystemMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.errors import GraphRecursionError
from langgraph.graph import StateGraph,START,END,MessagesState
from langgraph.prebuilt import ToolNode

from app.common.exceptions import BusinessException
from app.config import settings
from app.database import SessionLocal
from app.models.user import User
from app.schemas.assistant import ChatRequest
from app.schemas.reservation import ReservationCreateRequest
from app.services import rag_service,reservation_service

#预约状态码→文字，与Reservation模型的status字段注释对应
STATUS_TEXT={0:"已取消",1:"待审核",2:"已通过",3:"已拒绝"}

#工具名→给前端展示的文案，通过{tool:...}事件推送。
#前端解析器会静默忽略不认识的事件键，所以旧前端不改也兼容
TOOL_LABELS={
    "search_knowledge":"检索知识库",
    "list_labs":"查询实验室列表",
    "get_lab_detail":"查询实验室详情",
    "list_my_reservations":"查询我的预约",
    "create_reservation":"提交预约申请",
    "cancel_reservation":"取消预约",
}

SYSTEM_PROMPT_TEMPLATE="""你是"智能实验室预约系统"的智能助手，可以调用工具查询实验室、设备和预约信息，并帮用户提交或取消预约。
当前时间：{now}。用户说"明天"、"下周三"等相对时间时，以此为准换算成具体日期。
行为规则：
1. 调用create_reservation或cancel_reservation前，缺少关键信息（时段、实验室、用途、预约ID等）时必须先追问；信息齐全时向用户复述关键信息并确认后再执行，用户指令已经非常明确的可以直接执行；
2. 预约创建成功后，告知用户预约处于"待审核"状态，需要管理员通过后才能使用；
3. 涉及预约规则（取消政策、名额限制等）先调用search_knowledge检索，依据检索结果回答，检索不到就如实说不知道，不要编造；
4. 工具返回失败时，如实向用户解释失败原因，不要假装成功；
5. 用中文回答，简洁清晰。"""

def _sse(payload:dict)->str:
    """SSE协议格式：每条消息是 data: <json> 后跟一个空行"""
    return f"data: {json.dumps(payload,ensure_ascii=False)}\n\n"

@contextmanager
def _session():
    """每次工具调用自己开短会话：ToolNode对一条消息里的多个工具调用可能并行执行，
    共享一个Session不是线程安全的；随用随开随关也避免长请求期间连接被一直占着"""
    db=SessionLocal()
    try:
        yield db
    finally:
        db.close()

def _parse_dt(text:str)->datetime:
    """解析模型传来的时间字符串，兼容'2026-11-21 14:00'和ISO格式"""
    return datetime.fromisoformat(text.strip().replace("/","-"))

def _build_tools(user:User,pending_sources:list):
    """工具工厂：每次请求构建一套工具，闭包捕获当前登录用户——
    user_id来自JWT而不是模型输入，模型无法替别人查询/预约/取消。
    所有工具都是service层的薄包装：容量校验、归属校验、审核流程全部继承；
    BusinessException转成文本返回给模型，由模型向用户解释失败原因，而不是接口500。
    pending_sources用于收集search_knowledge的检索命中，外层生成器取走推给前端"""

    @tool
    def search_knowledge(query:str)->str:
        """检索系统知识库，获取预约规则、实验室与设备信息。涉及规则的问题必须先检索再回答。"""
        with _session() as db:
            hits=rag_service.get_index(db).search(query,top_k=5)
        for h in hits:
            pending_sources.append({"source":h["source"],"score":round(h["score"],4)})
        if not hits:
            return "知识库中没有检索到相关内容。"
        return "\n\n".join(
            f"[来源：{h['source']} 相关性：{h['score']:.3f}]\n{h['text']}" for h in hits
        )

    @tool
    def list_labs(keywords:str="")->str:
        """查询可预约的实验室列表，可按名称关键词过滤，返回实验室ID、名称、位置和容量。"""
        with _session() as db:
            page=reservation_service.get_bookable_lab_page(
                db,page=1,page_size=50,keywords=keywords or None
            )
        if not page.list:
            return "没有找到符合条件的实验室。"
        return "\n".join(
            f"id={lab.id} 名称：{lab.name} 位置：{lab.location or '未填写'} "
            f"容量：{lab.capacity if lab.capacity else '未设置'}人"
            for lab in page.list
        )

    @tool
    def get_lab_detail(lab_id:int)->str:
        """查询某个实验室的详情和它下面可预约的设备列表，预约具体设备时用这里返回的设备ID。"""
        try:
            with _session() as db:
                detail=reservation_service.get_lab_detail(db,lab_id)
        except BusinessException as e:
            return f"查询失败：{e.message}"
        lab=detail["lab"]
        lines=[
            f"实验室：{lab.name} 位置：{lab.location or '未填写'} "
            f"容量：{lab.capacity if lab.capacity else '未设置'}人"
        ]
        if detail["equipments"]:
            lines+=[
                f"设备id={e.id} 名称：{e.name} 型号：{e.model or '无'} "
                f"数量：{e.quantity if e.quantity else '-'}台"
                for e in detail["equipments"]
            ]
        else:
            lines.append("该实验室暂无可预约设备。")
        return "\n".join(lines)

    @tool
    def list_my_reservations(status:int|None=None)->str:
        """查询当前用户的预约记录，可按状态过滤：0-已取消，1-待审核，2-已通过，3-已拒绝，不传则查全部。"""
        with _session() as db:
            page=reservation_service.get_my_reservation_page(
                db,user_id=user.id,page=1,page_size=20,status=status
            )
        if not page.list:
            return "没有查到预约记录。"
        return "\n".join(
            f"id={r.id} 类型：{'实验室' if r.target_type=='lab' else '设备'} "
            f"实验室：{r.lab_name}"
            f"{'' if r.target_type=='lab' else f' 设备：{r.equipment_name}'} "
            f"时间：{r.start_time:%Y-%m-%d %H:%M}~{r.end_time:%Y-%m-%d %H:%M} "
            f"状态：{STATUS_TEXT.get(r.status,r.status)} 用途：{r.purpose or '-'}"
            for r in page.list
        )

    @tool
    def create_reservation(
        target_type:str,
        lab_id:int,
        start_time:str,
        end_time:str,
        equipment_id:int|None=None,
        purpose:str|None=None
    )->str:
        """提交预约申请（创建后为待审核状态，需管理员通过才生效）。
        target_type：lab=预约整个实验室，equipment=预约具体设备（必须同时给equipment_id，可先用get_lab_detail查到）。
        时间格式：YYYY-MM-DD HH:MM。"""
        try:
            data=ReservationCreateRequest(
                target_type=target_type,
                lab_id=lab_id,
                equipment_id=equipment_id,
                start_time=_parse_dt(start_time),
                end_time=_parse_dt(end_time),
                purpose=purpose
            )
        except ValueError:
            #pydantic的ValidationError是ValueError的子类，时间解析失败也走这里
            return "参数格式有误：时间请使用 YYYY-MM-DD HH:MM 格式后重试。"
        try:
            with _session() as db:
                r=reservation_service.create_reservation(db,user,data)
        except BusinessException as e:
            return f"预约提交失败：{e.message}"
        return (
            f"预约申请提交成功，预约ID={r.id}，"
            f"时间{r.start_time:%Y-%m-%d %H:%M}~{r.end_time:%Y-%m-%d %H:%M}，"
            f"当前为待审核状态，管理员通过后即可使用。"
        )

    @tool
    def cancel_reservation(reservation_id:int)->str:
        """取消当前用户的一条预约。只能取消未开始的、待审核或已通过的预约。"""
        try:
            with _session() as db:
                reservation_service.cancel_reservation(db,user.id,reservation_id)
        except BusinessException as e:
            return f"取消失败：{e.message}"
        return f"预约{reservation_id}已成功取消。"

    return [
        search_knowledge,
        list_labs,
        get_lab_detail,
        list_my_reservations,
        create_reservation,
        cancel_reservation,
    ]

def _build_graph(tools:list):
    """组装LangGraph状态图：agent↔tools经典循环。
    agent节点调用绑定了工具的LLM；条件边检查最新消息里有没有tool_calls：
    有→tools节点执行工具、结果作为ToolMessage回到agent；没有→结束，输出最终回答。
    每次请求都重新compile（毫秒级开销），换来工具闭包绑定当前用户，简单且无串号风险"""
    model=ChatOpenAI(
        model=settings.DEEPSEEK_MODEL,
        api_key=settings.DEEPSEEK_API_KEY,
        base_url=settings.DEEPSEEK_BASE_URL,
        streaming=True
    ).bind_tools(tools)

    async def agent_node(state:MessagesState):
        return {"messages":[await model.ainvoke(state["messages"])]}

    def should_continue(state:MessagesState):
        """条件边路由：模型这轮输出了工具调用就去tools节点，否则整个图结束"""
        last=state["messages"][-1]
        if getattr(last,"tool_calls",None):
            return "tools"
        return END

    graph=StateGraph(MessagesState)
    graph.add_node("agent",agent_node)
    graph.add_node("tools",ToolNode(tools))
    graph.add_edge(START,"agent")
    graph.add_conditional_edges("agent",should_continue)
    graph.add_edge("tools","agent")
    return graph.compile()

async def stream_agent_chat(req:ChatRequest,user:User):
    """异步生成器：LangGraph agent驱动多轮工具调用，SSE实时推送。
    事件契约兼容原RAG助手：{sources}/{content}/{error}/{done}，
    新增{tool:...}提示正在调用哪个工具。
    流式响应在接口返回后才被消费，不能用Depends(get_db)，
    数据库会话由每个工具通过_session()自开自关"""
    if not settings.DEEPSEEK_API_KEY:
        yield _sse({"error":"服务端未配置DEEPSEEK_API_KEY环境变量，无法调用大模型"})
        return

    pending_sources:list=[]
    graph=_build_graph(_build_tools(user,pending_sources))

    now=datetime.now()
    weekday="一二三四五六日"[now.weekday()]
    messages=[SystemMessage(content=SYSTEM_PROMPT_TEMPLATE.format(
        now=f"{now:%Y-%m-%d %H:%M} 星期{weekday}"
    ))]
    #前端传来的多轮历史转成LangGraph消息，再拼上本轮问题
    for m in req.history:
        messages.append(
            HumanMessage(content=m.content) if m.role=="user" else AIMessage(content=m.content)
        )
    messages.append(HumanMessage(content=req.message))

    def drain_sources():
        """把工具收集到的检索来源取空并拼成SSE事件，没有新来源返回None"""
        if not pending_sources:
            return None
        batch=pending_sources[:]
        pending_sources.clear()
        return _sse({"sources":batch})

    try:
        #两种流模式同时开：messages逐token推LLM输出，updates在每个节点完成时推状态变更
        async for mode,payload in graph.astream(
            {"messages":messages},stream_mode=["updates","messages"]
        ):
            s=drain_sources()
            if s:
                yield s
            if mode=="messages":
                chunk,_metadata=payload
                #只把AI消息的文本增量推给前端（工具调用轮的content通常为空）
                if (isinstance(chunk,AIMessageChunk)
                        and isinstance(chunk.content,str) and chunk.content):
                    yield _sse({"content":chunk.content})
            elif mode=="updates":
                #agent节点的输出里带tool_calls=模型决定了要调哪些工具，
                #在tools节点真正执行前先把提示推给前端
                update=payload.get("agent")
                if update:
                    for tc in getattr(update["messages"][-1],"tool_calls",None) or []:
                        yield _sse({"tool":TOOL_LABELS.get(tc["name"],tc["name"])})
        s=drain_sources()
        if s:
            yield s
    except GraphRecursionError:
        #循环次数超过LangGraph默认上限25，防止模型陷入无限调工具
        yield _sse({"error":"Agent执行步骤超限已终止，请简化问题后重试"})
        return
    except Exception as e:
        yield _sse({"error":f"Agent执行失败：{e}"})
        return
    yield _sse({"done":True})
