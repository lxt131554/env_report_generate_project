from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv
import os

# 加载环境变量
load_dotenv()
API_KEY = os.getenv("API_KEY")
API_BASE = os.getenv("API_BASE")
MODEL_NAME = os.getenv("LLM_MODEL")

# 初始化LLM
llm = ChatOpenAI(
        model_name=MODEL_NAME,
        temperature=0.3,
        base_url=API_BASE,
        api_key=API_KEY
    )

class EnvReportGenerator:
    def __init__(self):
        # 加载各模块Prompt模板
        self.base_info_prompt = self._load_base_info_prompt()
        self.engineering_prompt = self._load_engineering_prompt()
        self.protection_prompt = self._load_protection_prompt()

    def _load_base_info_prompt(self):
        """加载建设项目基本情况Prompt"""
        return ChatPromptTemplate.from_messages([
            ("system", """你是金属制造加工行业环评专家，根据用户提供的项目基本信息，生成符合《建设项目环境影响报告表（污染影响类）》规范的"建设项目基本情况"章节。
要求包含：项目名称、建设单位、建设地点、地理坐标、行业类别、建设性质、总投资、环保投资、用地面积、施工工期、规划符合性分析、产业政策符合性分析等核心内容。
需结合金属制品制造行业特点（如金属结构制造、钢管加工等），引用《产业结构调整指导目录》《三线一单》等相关政策。"""),
            ("user", "项目基本信息：{base_info}")
        ])

    def _load_engineering_prompt(self):
        """加载建设项目工程分析Prompt"""
        return ChatPromptTemplate.from_messages([
            ("system", """生成金属制造加工项目"工程分析"章节，需包含：
1. 项目建设内容（主体工程、辅助工程、环保工程）；
2. 生产规模及产品方案；
3. 原辅材料消耗（钢材、涂料、焊丝等）；
4. 主要生产设备清单；
5. 生产工艺流程及产污节点（焊接、切割、喷涂等环节的废气、废水、固废、噪声产生情况）。
需符合金属加工行业工艺特点，数据逻辑一致（如原辅材料用量与生产规模匹配）。"""),
            ("user", "项目工程信息：{engineering_info}")
        ])

    def _load_protection_prompt(self):
        """加载主要环境影响和保护措施Prompt"""
        return ChatPromptTemplate.from_messages([
            ("system", """生成金属制造加工项目"主要环境影响和保护措施"章节，需分模块（废气、废水、固废、噪声、土壤/地下水、环境风险）：
1. 废气：焊接烟尘、切割粉尘、喷涂VOCs的治理措施（如移动式收尘器、UV光催化+活性炭吸附等）；
2. 废水：生产废水循环利用、生活污水处理措施；
3. 固废：一般固废（边角料、除尘灰）、危险废物（废机油、废活性炭）的处置措施；
4. 噪声：低噪声设备选用、减震隔声措施；
5. 防渗措施：重点防渗区（危废暂存间）、一般防渗区（化粪池、循环水池）的防渗要求；
6. 环境风险：风险物质识别、防范措施及应急预案。
需引用相关排放标准（如GB16297、GB12348等）。"""),
            ("user", "项目环保相关信息：{protection_info}")
        ])

    def generate_section(self, prompt_template, input_data):
        """生成单个章节内容"""
        chain = prompt_template | llm
        response = chain.invoke(input_data)
        return response.content

    def generate_full_report(self, base_info, engineering_info, protection_info):
        """生成完整环评报告内容"""
        # 生成各核心章节
        base_section = self.generate_section(self.base_info_prompt, {"base_info": base_info})
        engineering_section = self.generate_section(self.engineering_prompt, {"engineering_info": engineering_info})
        protection_section = self.generate_section(self.protection_prompt, {"protection_info": protection_info})
        
        # 拼接完整报告（含固定章节）
        full_report = f"""
# 建设项目环境影响报告表（污染影响类）

## 一、建设项目基本情况
{base_section}

## 二、建设项目工程分析
{engineering_section}

## 三、区域环境质量现状、环境保护目标及评价标准
### （说明：本章节可根据项目所在地监测数据补充，默认引用区域达标情况）
1. 环境空气：项目所在区域为环境空气质量达标区，符合《环境空气质量标准》（GB3095-2012）二级标准；
2. 地表水环境：周边地表水水质符合《地表水环境质量标准》（GB3838-2002）Ⅲ类标准；
3. 声环境：厂界声环境符合《声环境质量标准》（GB3096-2008）3类标准；
4. 环境保护目标：厂界外500m范围内无集中式饮用水水源、自然保护区等敏感目标。

## 四、主要环境影响和保护措施
{protection_section}

## 五、环境保护措施监督检查清单
### （根据第四章环保措施整理，包含排放口、污染物、措施、执行标准）
| 要素       | 污染源       | 污染物       | 环境保护措施                     | 执行标准                     |
|------------|--------------|--------------|----------------------------------|------------------------------|
| 大气环境   | 焊接工序     | 颗粒物       | 移动式收尘器+密闭厂房+通风       | GB16297-1996无组织限值       |
| 大气环境   | 喷涂工序     | VOCs、颗粒物 | UV光催化+活性炭吸附+15m排气筒    | GB16297-1996、GB37822-2019   |
| 水环境     | 生活污水     | COD、氨氮等  | 化粪池预处理+园区污水处理厂     | GB/T31962-2015 B级标准       |
| 固体废物   | 危险废物     | 废机油、废活性炭 | 危废暂存间+有资质单位处置       | GB18597-2001                 |
| 噪声环境   | 生产设备     | 设备噪声     | 低噪声设备+基础减震+厂房隔声     | GB12348-2008 3类标准         |

## 六、结论
本项目建设符合国家产业政策和园区规划要求，选址合理。项目在严格落实本报告提出的各项环保措施后，废气、废水、噪声、固体废物均能达标排放或妥善处置，对周边环境影响较小，从环境保护角度分析，项目建设可行。
        """
        return full_report