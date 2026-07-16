# -*- coding: utf-8 -*-
import gradio as gr
from hooks.manufacture_of_automotive_parts_and_accessories_hooks import (
    collect_project_info,
    collect_gen_params,
    collect_construction_unit_info,
    collect_preparation_unit_info,
    collect_project_details_info,
    collect_chapter3_info,
    create_upload_handler,
    create_excel_upload_handler,
    get_compliance_template,
    get_excel_template,
    get_content_template,
    generate_section_content,
    generate_full_report
)
from prompts.manufacture_of_automotive_parts_and_accessories_prompts import section_orders
from utils.validator_utils import validate_air_quality, validate_water_quality

def build_auto_parts_ui():
    """构建汽车零部件及配件制造环评报告专用UI"""
    with gr.Blocks() as ui:
        gr.Markdown("# 🚗 汽车零部件及配件制造环评报告生成系统")
        
        # 1. 基础信息配置（合并展示）
        with gr.Tab("1. 基础信息配置"):
            
            # 1.1 建设项目基本信息
            with gr.Accordion("1.1 建设项目基本信息", open=True):
                gr.Markdown("#### 基本标识")
                with gr.Row():
                    project_name = gr.Textbox(label="建设项目名称", value="年产50万套汽车零部件项目")
                    project_no = gr.Textbox(label="项目代码", value="2023-440114-04-01-123456")
                
                gr.Markdown("#### 地点与性质")
                with gr.Row():
                    project_location = gr.Textbox(label="建设地点", value="广州市花都区新雅街XX工业园")
                    project_coordinates = gr.Textbox(label="地理坐标", value="东经113.1234，北纬23.1234")
                    construction_nature = gr.Dropdown(label="建设性质", choices=["新建", "改建", "扩建", "技术改造"], value="新建")
                
                gr.Markdown("#### 行业与申报")
                with gr.Row():
                    national_industry_category = gr.Textbox(label="国民经济行业类别", value="C3670 汽车零部件及配件制造")
                    project_industry_category = gr.Textbox(label="建设项目行业类别", value="七十一、汽车制造业 36 - 71 汽车零部件及配件制造 367")
                    declaration_status = gr.Dropdown(label="申报情形", choices=["首次申报项目", "不予批准后再次申报项目", "超五年重新审核项目", "重大变动重新报批项目"], value="首次申报项目")
                
                gr.Markdown("#### 投资与规模")
                with gr.Row():
                    total_investment = gr.Number(label="总投资（万元）", value=1000)
                    environmental_investment = gr.Number(label="环保投资（万元）", value=50)
                    environmental_investment_ratio = gr.Number(label="环保投资占比（%）", value=5.0)
                
                with gr.Row():
                    construction_period = gr.Textbox(label="施工工期", value="12个月")
                    land_area = gr.Number(label="用地（用海）面积（㎡）", value=5000)
                    start_construction_desc = gr.Textbox(label="是否开工建设", value="否，尚未开工")

                gr.Markdown("#### 审批与联系")
                with gr.Row():
                    approval_department = gr.Textbox(label="审批部门（选填）", value="花都区发改局")
                    approval_no = gr.Textbox(label="审批文号（选填）", value="花发改核[2023]100号")
                    contact_person = gr.Textbox(label="联系人", value="张三")
                    contact_phone = gr.Textbox(label="联系方式", value="13800138000")
                
                project_submit_btn = gr.Button("✅ 保存项目信息", variant="secondary", size="sm")
                project_output = gr.Textbox(label="保存状态", interactive=False, show_label=False)
                
                project_submit_btn.click(
                    collect_project_info,
                    inputs=[
                        project_name, project_no, project_location, project_coordinates, 
                        construction_nature, national_industry_category, project_industry_category,
                        declaration_status, total_investment, environmental_investment, 
                        environmental_investment_ratio, construction_period, land_area,
                        start_construction_desc, approval_department, approval_no,
                        contact_person, contact_phone
                    ],
                    outputs=[project_output]
                )
            
            # 1.2 关键生成参数
            with gr.Accordion("1.2 关键生成参数（生成报告必备）", open=True):
                gr.Markdown("ℹ️ **用于LLM生成的关键上下文参数**")
                with gr.Row():
                    project_industry = gr.Textbox(label="项目行业类别", value="C3670汽车零部件及配件制造")
                    project_region = gr.Textbox(label="项目所在区域", value="广州市花都区")
                    project_address = gr.Textbox(label="项目详细地址", value="广州市花都区新雅街XX路XX号")
                with gr.Row():
                    land_nature = gr.Textbox(label="用地性质", value="工业用地")
                    compliance_info = gr.Textbox(label="补充合规信息", value="不属于两高项目，不在生态红线内")
                
                params_submit_btn = gr.Button("✅ 保存关键参数", variant="secondary", size="sm")
                params_output = gr.Textbox(label="保存状态", interactive=False, show_label=False)
                
                params_submit_btn.click(
                    collect_gen_params,
                    inputs=[project_industry, project_region, project_address, land_nature, compliance_info],
                    outputs=[params_output]
                )

            # 1.3 建设单位信息
            with gr.Accordion("1.3 建设单位信息", open=False):
                with gr.Row():
                    with gr.Column(scale=1):
                        construction_unit = gr.Textbox(label="建设单位名称", value="广州XX汽车零部件有限公司")
                        construction_credit_code = gr.Textbox(label="统一社会信用代码", value="91440100MA59XXXXXX")
                        construction_legal_rep = gr.Textbox(label="法定代表人", value="李四")
                    with gr.Column(scale=1):
                        construction_main_responsible = gr.Textbox(label="主要负责人", value="李四")
                        construction_manager = gr.Textbox(label="直接负责的主管人员", value="王五")

                construction_submit_btn = gr.Button("✅ 保存建设单位信息", variant="secondary", size="sm")
                construction_output = gr.Textbox(label="保存状态", interactive=False, show_label=False)

                construction_submit_btn.click(
                    collect_construction_unit_info,
                    inputs=[construction_unit, construction_credit_code, construction_legal_rep, construction_main_responsible, construction_manager],
                    outputs=[construction_output]
                )

            # 1.4 编制单位信息
            with gr.Accordion("1.4 编制单位及人员情况", open=False):
                gr.Markdown("### 1. 编制单位基本信息")
                with gr.Row():
                    preparation_unit = gr.Textbox(label="编制单位名称", value="广州XX环境技术有限公司")
                    preparation_credit_code = gr.Textbox(label="统一社会信用代码", value="91440100MA4L654321")
                    preparation_legal_rep = gr.Textbox(label="法定代表人", value="赵六")

                gr.Markdown("### 2. 编制主持人信息")
                with gr.Row():
                    preparation_host_name = gr.Textbox(label="编制主持人姓名", value="孙七")
                    preparation_host_cert_id = gr.Textbox(label="职业资格证书管理号", value="2016035430350000003512340000")
                    preparation_host_credit_id = gr.Textbox(label="信用编号", value="BH012345")
                
                gr.Markdown("### 3. 主要编制人员信息")
                with gr.Row():
                    main_compiler_name = gr.Textbox(label="姓名", value="周八")
                    main_compiler_content = gr.Textbox(label="主要编写内容", value="第一章、第二章")
                    main_compiler_credit_id = gr.Textbox(label="信用编号", value="BH012346")

                preparation_submit_btn = gr.Button("✅ 保存编制单位信息", variant="secondary", size="sm")
                preparation_output = gr.Textbox(label="保存状态", interactive=False, show_label=False)

                preparation_submit_btn.click(
                    collect_preparation_unit_info,
                    inputs=[
                        preparation_unit, preparation_credit_code, preparation_legal_rep,
                        preparation_host_name, preparation_host_cert_id, preparation_host_credit_id,
                        main_compiler_name, main_compiler_content, main_compiler_credit_id
                    ],
                    outputs=[preparation_output]
                )

        # 第一章 建设项目基本情况
        with gr.Tab("第一章 建设项目基本情况"):
             gr.Markdown("## 📂 第一章资料上传")
             
             with gr.Group():
                gr.Markdown("### 1.4 其他符合性分析补充材料")
                gr.Markdown("请下载模板，填写完成后上传。系统将自动提取内容并整合到报告的「1.4 其他符合性分析」章节中。")
                
                with gr.Row():
                     # 模板下载区
                    tmpl_path = get_compliance_template()
                    if tmpl_path:
                         gr.File(value=tmpl_path, label="📥 下载《其他相符性分析》模板", interactive=False)
                    else:
                         gr.Markdown("⚠️ 模板文件未找到，请检查 templates 目录")
                    
                    # 上传区
                    upload_file = gr.File(label="📤 上传填写后的文件 (.docx)", file_types=[".docx"], file_count="single")
                
                upload_status = gr.Textbox(label="处理状态", interactive=False, show_label=True)
                
                # 动态生成特定章节的处理函数
                upload_file.upload(
                    create_upload_handler("extra_compliance_content"),
                    inputs=[upload_file],
                    outputs=[upload_status]
                )

        # 第二章 建设项目工程分析
        with gr.Tab("第二章 建设项目工程分析"):
            gr.Markdown("## 📝 第二章工程参数配置")
            with gr.Accordion("2.0 关键工程参数录入", open=True):
                 gr.Markdown("#### 2.1 & 2.2 基本概况")
                 with gr.Row():
                     existing_project_condition = gr.Textbox(label="现有项目情况", value="无现有项目")
                     project_construction_reason = gr.Textbox(label="项目建设缘由", value="为满足市场需求，建设新生产线")
                 with gr.Row():
                     building_area = gr.Number(label="建筑面积（㎡）", value=5000)
                     construction_content_detail = gr.Textbox(label="建设内容详情", value="建设生产车间1栋，仓库1栋，办公楼1栋")
                 
                 gr.Markdown("#### 2.3 工程组成详情")
                 with gr.Row():
                     with gr.Column():
                         main_project_detail = gr.Textbox(label="主体工程详情", value="拟建注塑生产线2条，组装生产线4条", lines=3)
                         auxiliary_project_detail = gr.Textbox(label="辅助工程详情", value="原材料仓库、成品仓库、模具维修间", lines=3)
                     with gr.Column():
                         public_project_detail = gr.Textbox(label="公用工程详情", value="供水、供电依托市政管网", lines=3)
                         environmental_project_detail = gr.Textbox(label="环保工程详情", value="注塑废气采用UV光解+活性炭吸附处理", lines=3)
                     
                 with gr.Row():
                     table_number = gr.Textbox(label="项目工程组成表格编号", value="2-3", scale=1)

                 gr.Markdown("#### 2.7 污染现状治理设施")
                 with gr.Row():
                    total_water_usage = gr.Textbox(label="总用水量", value="1000t/a")
                    sewage_plant_name = gr.Textbox(label="污水处理厂名称", value="新华污水处理厂")
                    wastewater_process = gr.Textbox(label="生产废水处理工艺", value="隔油沉淀+三级化粪池")
                 with gr.Row():
                    exhaust_gas_type = gr.Textbox(label="废气类型", value="VOCs、破碎粉尘")
                    collection_process = gr.Textbox(label="收集处理工艺", value="集气罩+活性炭吸附")
                    chimney_height = gr.Textbox(label="排气筒高度", value="15m")

                 details_submit_btn = gr.Button("✅ 保存工程详细信息", variant="secondary", size="sm")
                 details_output = gr.Textbox(label="保存状态", interactive=False, show_label=False)
                 
                 details_submit_btn.click(
                     collect_project_details_info,
                     inputs=[
                         existing_project_condition, project_construction_reason,
                         building_area, construction_content_detail,
                         main_project_detail, auxiliary_project_detail,
                         public_project_detail, environmental_project_detail,
                         table_number,
                         total_water_usage, sewage_plant_name, wastewater_process,
                         exhaust_gas_type, collection_process, chimney_height
                     ],
                     outputs=[details_output]
                 )

            gr.Markdown("## 📂 第二章资料上传")
            
            with gr.Group():
                gr.Markdown("### 2.1 项目由来及概况补充材料")
                gr.Markdown("请上传关于项目由来、建设背景的详细说明文件。")
                
                with gr.Row():
                    tmpl_2_1 = get_content_template("项目由来概述.docx")
                    if tmpl_2_1:
                         gr.File(value=tmpl_2_1, label="📥 下载模板", interactive=False, show_label=False, height=80)
                    else:
                        gr.Markdown("⚠️ 模板未找到")
                    
                    upload_file_2_1 = gr.File(label="📤 上传文件 (.docx)", file_types=[".docx"], file_count="single", height=100)
                
                status_2_1 = gr.Textbox(label="处理状态", interactive=False, show_label=False)
                
                # 绑定 prompt 中的 {project_origin_content} 变量
                upload_file_2_1.upload(
                    create_upload_handler("project_origin_content"),
                    inputs=[upload_file_2_1],
                    outputs=[status_2_1]
                )

            with gr.Group():
                gr.Markdown("### 2.2 建设内容及规模补充材料")
                gr.Markdown("请上传关于建设内容及规模的详细说明文件。")

                with gr.Row():
                    tmpl_2_2 = get_content_template("建设项目及规模.docx")
                    if tmpl_2_2:
                         gr.File(value=tmpl_2_2, label="📥 下载模板", interactive=False, show_label=False, height=80)
                    else:
                        gr.Markdown("⚠️ 模板未找到")
                    
                    upload_file_2_2 = gr.File(label="📤 上传文件 (.docx)", file_types=[".docx"], file_count="single", height=100)
                
                status_2_2 = gr.Textbox(label="处理状态", interactive=False, show_label=False)
                
                # 绑定 prompt 中的 {engineering_content} 变量
                upload_file_2_2.upload(
                    create_upload_handler("engineering_content"),
                    inputs=[upload_file_2_2],
                    outputs=[status_2_2]
                )

            with gr.Group():
                gr.Markdown("### 2.3 项目组成补充材料")
                gr.Markdown("请上传关于项目组成的详细说明文件。")

                with gr.Row():
                    tmpl_2_3 = get_content_template("项目组成.docx")
                    if tmpl_2_3:
                         gr.File(value=tmpl_2_3, label="📥 下载模板", interactive=False, show_label=False, height=80)
                    else:
                        gr.Markdown("⚠️ 模板未找到")
                
                    upload_file_2_3 = gr.File(label="📤 上传文件 (.docx)", file_types=[".docx"], file_count="single", height=100)
                
                status_2_3 = gr.Textbox(label="处理状态", interactive=False, show_label=False)
                
                # 绑定 prompt 中的 {project_composition_content} 变量
                upload_file_2_3.upload(
                    create_upload_handler("project_composition_content"),
                    inputs=[upload_file_2_3],
                    outputs=[status_2_3]
                )

            with gr.Accordion("2.4 - 2.6 表格数据导入", open=True):
                gr.Markdown("请下载模板，填写后上传。系统将自动转换为标准表格格式。")
                
                # 2.4 原辅材料
                with gr.Group():
                    gr.Markdown("#### 2.4 主要原辅材料")
                    with gr.Row():
                        tmpl_2_4 = get_excel_template("second/主要原辅材料（示例）.xlsx")
                        if tmpl_2_4:
                            gr.File(value=tmpl_2_4, label="📥 下载模板", interactive=False, show_label=False, height=80) 
                        else:
                            gr.Markdown("⚠️ 模板未找到")

                        up_2_4 = gr.File(label="📤 上传Excel", file_types=[".xlsx", ".xls"], file_count="single", height=100)
                        
                    st_2_4 = gr.Textbox(label="状态", interactive=False, show_label=False)
                    up_2_4.upload(
                        create_excel_upload_handler("material_table_html", [30, 80, 30, 60, 70, 70, 84]),
                        inputs=[up_2_4],
                        outputs=[st_2_4]
                    )

                # 2.5 理化性质
                with gr.Group():
                    gr.Markdown("#### 2.5 原辅材料理化性质")
                    with gr.Row():
                        tmpl_2_5 = get_excel_template("second/原辅材料化学性质表（示例）.xlsx")
                        if tmpl_2_5:
                             gr.File(value=tmpl_2_5, label="📥 下载模板", interactive=False, show_label=False, height=80)
                        else:
                            gr.Markdown("⚠️ 模板未找到")
                        
                        up_2_5 = gr.File(label="📤 上传Excel", file_types=[".xlsx", ".xls"], file_count="single", height=100)
                        
                    st_2_5 = gr.Textbox(label="状态", interactive=False, show_label=False)
                    up_2_5.upload(
                        create_excel_upload_handler("properties_table_html", [40, 100, 284]),
                        inputs=[up_2_5],
                        outputs=[st_2_5]
                    )

                # 2.6 设备清单
                with gr.Group():
                    gr.Markdown("#### 2.6 主要生产设备清单")
                    with gr.Row():
                        tmpl_2_6 = get_excel_template("second/主要产品设备清单（示例）.xlsx")
                        if tmpl_2_6:
                             gr.File(value=tmpl_2_6, label="📥 下载模板", interactive=False, show_label=False, height=80)
                        else:
                            gr.Markdown("⚠️ 模板未找到")
                        
                        up_2_6 = gr.File(label="📤 上传Excel", file_types=[".xlsx", ".xls"], file_count="single", height=100)

                    st_2_6 = gr.Textbox(label="状态", interactive=False, show_label=False)
                    up_2_6.upload(
                        create_excel_upload_handler("equipment_table_html", [30, 100, 70, 30, 70, 124]),
                        inputs=[up_2_6],
                        outputs=[st_2_6]
                    )

        # 第三章 区域环境质量现状
        with gr.Tab("第三章 区域环境质量现状"):
            gr.Markdown("## 🌍 第三章 环境质量与评价")
            
            with gr.Accordion("3.0 关键评价参数", open=True):
                gr.Markdown("请核对并修改以下关键参数，将用于生成第三章文本内容。")
                with gr.Row():
                    acoustic_environment_zone = gr.Dropdown(
                        label="声环境功能区类别",
                        choices=["1类", "2类", "3类", "4类"],
                        value="2类"
                    )
                    project_construction_method = gr.Textbox(
                        label="项目建设方式", 
                        value="租用已建成厂房进行生产"
                    )
                with gr.Row():
                    ground_treatment_measures = gr.Textbox(
                        label="地面处理措施", 
                        value="地面已全面硬底化，并采取防渗防腐处理"
                    )
                with gr.Row():
                    pollutant_discharge_situation = gr.Textbox(
                        label="污染物排放情况", 
                        value="不产生重金属、持久性有机污染物等有毒有害物质，无生产废水产生，生活污水经预处理后间接排入市政管网，大气污染物不含毒有害组分，无土壤、地下水沉降污染风险",
                        lines=2
                    )
                
                chapter3_submit_btn = gr.Button("✅ 保存第三章参数", variant="secondary", size="sm")
                chapter3_output = gr.Textbox(label="保存状态", interactive=False, show_label=False)

                chapter3_submit_btn.click(
                    collect_chapter3_info,
                    inputs=[
                        acoustic_environment_zone,
                        project_construction_method,
                        ground_treatment_measures,
                        pollutant_discharge_situation
                    ],
                    outputs=[chapter3_output]
                )

            gr.Markdown("### 监测数据上传")
            gr.Markdown("请上传环境监测数据的Excel表格，系统将自动生成对应的评价章节。")

            with gr.Row():
                # 3.1.1 空气质量
                with gr.Column():
                    gr.Markdown("#### 3.1.1 环境空气质量现状")
                    with gr.Group():
                        tmpl_3_1 = get_excel_template("third/常见污染物现状指标（示例）.xlsx")
                        if tmpl_3_1:
                            gr.File(value=tmpl_3_1, label="📥 下载模板", interactive=False, show_label=False, height=80)
                        else:
                            gr.Markdown("⚠️ 模板未找到")
                        
                        up_3_1_1 = gr.File(label="📤 上传空气质量Excel", file_types=[".xlsx", ".xls"], file_count="single", height=120)
                        st_3_1_1 = gr.Textbox(label="处理状态", interactive=False)
                        
                        up_3_1_1.upload(
                            create_excel_upload_handler(
                                "air_quality_table_html", 
                                [60, 100, 80, 60, 60, 64],
                                validator=validate_air_quality,
                                conclusion_key="air_quality_conclusion"
                            ),
                            inputs=[up_3_1_1],
                            outputs=[st_3_1_1]
                        )

                # 3.1.2 水环境质量
                with gr.Column():
                    gr.Markdown("#### 3.1.2 水环境质量现状")
                    with gr.Group():
                        tmpl_3_2 = get_excel_template("third/水质量检测指标（示例）.xlsx")
                        if tmpl_3_2:
                            gr.File(value=tmpl_3_2, label="📥 下载模板", interactive=False, show_label=False, height=80)
                        else:
                            gr.Markdown("⚠️ 模板未找到")

                        up_3_1_2 = gr.File(label="📤 上传水环境Excel", file_types=[".xlsx", ".xls"], file_count="single", height=120)
                        st_3_1_2 = gr.Textbox(label="处理状态", interactive=False)

                        up_3_1_2.upload(
                            create_excel_upload_handler(
                                "water_quality_table_html", 
                                [80, 60, 40, 100, 60, 84],
                                validator=validate_water_quality,
                                conclusion_key="water_quality_conclusion"
                            ),
                            inputs=[up_3_1_2],
                            outputs=[st_3_1_2]
                        )

            with gr.Row():
                 # 3.2.1 大气环境保护目标
                 with gr.Column():
                    gr.Markdown("#### 3.2.1 大气环境保护目标")
                    with gr.Group():
                        tmpl_3_2_1 = get_excel_template("third/大气环境保护目标（示例）.xlsx")
                        if tmpl_3_2_1:
                            gr.File(value=tmpl_3_2_1, label="📥 下载模板", interactive=False, show_label=False, height=80)
                        else:
                            gr.Markdown("⚠️ 模板未找到")

                        up_3_2_1 = gr.File(label="📤 上传保护目标Excel", file_types=[".xlsx", ".xls"], file_count="single", height=120)
                        st_3_2_1 = gr.Textbox(label="处理状态", interactive=False)

                        up_3_2_1.upload(
                            create_excel_upload_handler("environmental_protection_target_table_html", [40, 100, 60, 60, 60, 60, 80, 60, 60]),
                            inputs=[up_3_2_1],
                            outputs=[st_3_2_1]
                        )
                 
                 # 3.3 排放标准
                 with gr.Column():
                    gr.Markdown("#### 3.3.1 & 3.3.2 污染物排放标准")
                    
                    # 3.3.1 水
                    with gr.Group():
                        gr.Markdown("**3.3.1 水污染物**")
                        tmpl_3_3_1 = get_excel_template("third/水污染排放控制标准（示例）.xlsx")
                        if tmpl_3_3_1:
                            gr.File(value=tmpl_3_3_1, label="📥 下载模板", interactive=False, show_label=False, height=80)
                        
                        up_3_3_1 = gr.File(label="📤 上传水排放Excel", file_types=[".xlsx", ".xls"], file_count="single", height=120)
                        st_3_3_1 = gr.Textbox(label="处理状态", interactive=False)
                        up_3_3_1.upload(
                            create_excel_upload_handler("water_pollutant_standard_table_html", [100, 100, 100, 100]), # 估算宽度
                            inputs=[up_3_3_1],
                            outputs=[st_3_3_1]
                        )
                    
                    # 3.3.2 气
                    with gr.Group():
                        gr.Markdown("**3.3.2 大气污染物**")
                        tmpl_3_3_2 = get_excel_template("third/大气污染物排放控制标准（示例）.xlsx")
                        if tmpl_3_3_2:
                            gr.File(value=tmpl_3_3_2, label="📥 下载模板", interactive=False, show_label=False, height=80)
                        
                        up_3_3_2 = gr.File(label="📤 上传气排放Excel", file_types=[".xlsx", ".xls"], file_count="single", height=120)
                        st_3_3_2 = gr.Textbox(label="处理状态", interactive=False)
                        up_3_3_2.upload(
                            create_excel_upload_handler("air_pollutant_standard_table_html", [80, 80, 80, 80, 100]), # 估算宽度
                            inputs=[up_3_3_2],
                            outputs=[st_3_3_2]
                        )

            # 新增第四章 Tab
        with gr.Tab("第四章 环保措施"):
                gr.Markdown("### 主要环保措施表格上传")
                
                with gr.Row():
                    # 4.2.1 废水
                    with gr.Group():
                        gr.Markdown("**4.2.1 生活污水排放**")
                        tmpl_4_2_1 = get_excel_template("fourth/生活污水排放情况表（示例）.xlsx")
                        if tmpl_4_2_1:
                            gr.File(value=tmpl_4_2_1, label="📥 下载模板", interactive=False, show_label=False, height=80)
                            
                        up_4_2_1 = gr.File(label="📤 上传生活污水Excel", file_types=[".xlsx", ".xls"], file_count="single", height=120)
                        st_4_2_1 = gr.Textbox(label="状态", interactive=False, show_label=False)
                        up_4_2_1.upload(
                            create_excel_upload_handler("domestic_sewage_table_html"),
                            inputs=[up_4_2_1],
                            outputs=[st_4_2_1]
                        )
                    
                    # 4.2.3 废气
                    with gr.Group():
                        gr.Markdown("**4.2.3 废气收集**")
                        tmpl_4_2_3 = get_excel_template("fourth/废气收集效率参考值表（示例）.xlsx")
                        if tmpl_4_2_3:
                            gr.File(value=tmpl_4_2_3, label="📥 下载模板", interactive=False, show_label=False, height=80)

                        up_4_2_3 = gr.File(label="📤 上传废气收集Excel", file_types=[".xlsx", ".xls"], file_count="single", height=120)
                        st_4_2_3 = gr.Textbox(label="状态", interactive=False, show_label=False)
                        up_4_2_3.upload(
                            create_excel_upload_handler("waste_gas_table_html"),
                            inputs=[up_4_2_3],
                            outputs=[st_4_2_3]
                        )

                with gr.Row():
                    # 4.2.4 噪声
                    with gr.Group():
                        gr.Markdown("**4.2.4 噪声预测**")
                        tmpl_4_2_4 = get_excel_template("fourth/噪声预测结果表（示例）.xlsx")
                        if tmpl_4_2_4:
                            gr.File(value=tmpl_4_2_4, label="📥 下载模板", interactive=False, show_label=False, height=80)

                        up_4_2_4 = gr.File(label="📤 上传噪声预测Excel", file_types=[".xlsx", ".xls"], file_count="single", height=120)
                        st_4_2_4 = gr.Textbox(label="状态", interactive=False, show_label=False)
                        up_4_2_4.upload(
                            create_excel_upload_handler("noise_table_html"),
                            inputs=[up_4_2_4],
                            outputs=[st_4_2_4]
                        )

                    # 4.2.5 固废
                    with gr.Group():
                        gr.Markdown("**4.2.5 固废处置**")
                        tmpl_4_2_5 = get_excel_template("fourth/固体废物产生及处置一览表（示例）.xlsx")
                        if tmpl_4_2_5:
                            gr.File(value=tmpl_4_2_5, label="📥 下载模板", interactive=False, show_label=False, height=80)

                        up_4_2_5 = gr.File(label="📤 上传固废处置Excel", file_types=[".xlsx", ".xls"], file_count="single", height=120)
                        st_4_2_5 = gr.Textbox(label="状态", interactive=False, show_label=False)
                        up_4_2_5.upload(
                            create_excel_upload_handler("solid_waste_table_html"),
                            inputs=[up_4_2_5],
                            outputs=[st_4_2_5]
                        )

            # 新增第五章 Tab
        with gr.Tab("第五章 监管清单"):
                gr.Markdown("### 环保措施监督检查清单")
                with gr.Group():
                    gr.Markdown("**环境保护措施监督检查清单**")
                    tmpl_5_1 = get_excel_template("fifth/环境保护措施监督检查清单表（示例）.xlsx")
                    if tmpl_5_1:
                        gr.File(value=tmpl_5_1, label="📥 下载模板", interactive=False, show_label=False, height=80)

                    up_5_1 = gr.File(label="📤 上传监管清单Excel", file_types=[".xlsx", ".xls"], file_count="single")
                    st_5_1 = gr.Textbox(label="状态", interactive=False, show_label=False)
                    up_5_1.upload(
                        create_excel_upload_handler("supervision_checklist_table_html"),
                        inputs=[up_5_1],
                        outputs=[st_5_1]
                    )
            
        gr.Markdown("---")
        gr.Markdown("📊 **说明**：上传的Excel表格将直接替换报告中对应章节的表格内容。若不上传，将使用系统默认的占位数据。")

        # 4. 报告生成
        with gr.Tab("4. 报告生成"):

            gr.Markdown("## 📄 报告生成")
            section_dropdown = gr.Dropdown(
                choices=section_orders,
                label="选择生成章节",
                value=section_orders[0] if section_orders else "编制单位和编制人员情况表"
            )
            generate_btn = gr.Button("🚀 生成单章预览")
            result_output = gr.Markdown(label="生成结果预览")
            
            generate_btn.click(
                generate_section_content,
                inputs=[section_dropdown],
                outputs=[result_output]
            )
            
            gr.Markdown("---")
            generate_full_btn = gr.Button("📑 生成完整Word报告", variant="primary")
            file_output = gr.File(label="下载报告")
            
            generate_full_btn.click(
                generate_full_report,
                inputs=[],
                outputs=[file_output]
            )

    return ui
