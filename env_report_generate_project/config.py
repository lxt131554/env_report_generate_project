
import os


TIMEOUT=300  # 请求超时时间，单位为秒

PROJECT_ROOT=os.path.dirname(os.path.abspath(__file__))  # 项目根目录
TEMPLATE_DIR=os.path.join(PROJECT_ROOT, "templates")  # 模板文件目录
TMP_DIR=os.path.join(PROJECT_ROOT, "tmp")  # 临时文件目录