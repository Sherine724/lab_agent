from pydantic_settings import BaseSettings,SettingsConfigDict
from pathlib import Path
#项目根路径
BASE_DIR=Path(__file__).resolve().parent.parent
class Settings(BaseSettings):
    DATABASE_URL:str
    JWT_SECRET_KEY:str
    JWT_EXPIRE_HOURS:int=24
    JWT_ALGORITHM:str="HS256"
    #过期待审核预约的后台扫描间隔（秒），可在.env里用RESERVATION_SCAN_INTERVAL_SECONDS覆盖
    RESERVATION_SCAN_INTERVAL_SECONDS:int=300
    #对话助手：key从环境变量DEEPSEEK_API_KEY读取，没配时为None，助手接口会返回友好提示而不是启动崩溃
    DEEPSEEK_API_KEY:str|None=None
    DEEPSEEK_BASE_URL:str="https://api.deepseek.com"
    DEEPSEEK_MODEL:str="deepseek-flash"
    #RAG embedding模型，首次使用会从HF镜像下载
    EMBEDDING_MODEL:str="shibing624/text2vec-base-chinese"
    #应用启动后是否在后台预热向量索引；关闭则退回首次提问时懒加载
    RAG_WARMUP_ON_STARTUP:bool=True
    model_config=SettingsConfigDict(
        env_file=BASE_DIR/".env",
        env_file_encoding="utf-8"
    )
settings=Settings()

#允许跨域访问的前端源，CORSMiddleware和500兜底处理器都要用，只在这里定义一份
CORS_ORIGINS=[
    "http://localhost:5173",
    "http://127.0.0.1:5173"
]

UPLOAD_DIR=BASE_DIR/"uploads"
UPLOAD_DIR.mkdir(parents=True,exist_ok=True)
MAX_FILE_SIZE=100*1024*1024  #100MB

ALLOWED_EXTENSIONS={
    ".jpg",
    ".jpeg",
    ".png",
    ".gif",
    ".webp",
    ".pdf",
    ".doc",
    ".docx",
    ".xls",
    ".xlsx",
    ".zip"
}