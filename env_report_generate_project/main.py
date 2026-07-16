from gradios.manufacture_of_automotive_parts_and_accessories_ui import build_auto_parts_ui

if __name__ == "__main__":
    demo = build_auto_parts_ui()
    demo.launch(server_port=7860, inbrowser=True, share=False, debug=True)