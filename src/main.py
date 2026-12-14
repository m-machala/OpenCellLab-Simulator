import os
import runpy
import sys


def run_headless_script(script_path, script_arguments):
    script_path = os.path.abspath(script_path)
    sys.argv = [script_path] + script_arguments
    script_directory = os.path.dirname(script_path)
    sys.path.insert(0, script_directory)
    try:
        runpy.run_path(script_path, run_name="__main__")
    finally:
        sys.path.remove(script_directory)


def run_gui():
    if os.environ.get("XDG_SESSION_TYPE") == "wayland":
        os.environ["QT_QPA_PLATFORM"] = "xcb"

    from UserInterface import WelcomeScreen
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtGui import QIcon
    from PyQt6.QtCore import QSize

    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    main_window = WelcomeScreen()

    icon = QIcon()
    file_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons")
    icon.addFile(os.path.join(file_path, "16x16.png"), QSize(16, 16))
    icon.addFile(os.path.join(file_path, "32x32.png"), QSize(32, 32))
    icon.addFile(os.path.join(file_path, "48x48.png"), QSize(48, 48))
    icon.addFile(os.path.join(file_path, "64x64.png"), QSize(64, 64))
    icon.addFile(os.path.join(file_path, "128x128.png"), QSize(128, 128))
    app.setWindowIcon(icon)
    main_window.setWindowTitle("Open Cell Lab")

    main_window.show()
    return app.exec()


def main(arguments=None):
    arguments = list(sys.argv[1:] if arguments is None else arguments)
    if arguments and arguments[0] == "--headless":
        if len(arguments) < 2:
            raise SystemExit("Usage: python src\\main.py --headless SCRIPT [SCRIPT_ARGS ...]")
        run_headless_script(arguments[1], arguments[2:])
        return 0
    return run_gui()


if __name__ == "__main__":
    sys.exit(main())
