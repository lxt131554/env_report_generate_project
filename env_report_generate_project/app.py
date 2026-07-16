
from gradios.manufacture_of_automotive_parts_and_accessories_ui import build_auto_parts_ui
if __name__ == "__main__":
    ui = build_auto_parts_ui()
    ui.launch(server_name="127.0.0.1", server_port=7862, inbrowser=True) # Changed port to 7862

