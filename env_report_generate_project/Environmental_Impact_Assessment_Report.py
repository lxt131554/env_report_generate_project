from gradios.manufacture_of_daily_use_medical_rubber_products_ui import create_daily_use_medical_rubber_products_ui
# 日用医用橡胶制品制造
if __name__ == "__main__":
    demo = create_daily_use_medical_rubber_products_ui()
    # 启动应用
    demo.launch(
        server_port=7861,
        share=False,
        inbrowser=True  # 自动打开浏览器
    )