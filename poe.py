import importlib
import os
import sys
from time import sleep
import threading

import win32api
import win32clipboard
import win32con
import win32gui
from pynput import keyboard

# ===================== 坐标配置区 =====================
TOOLTIP_POS = (1100, 600)    # F1 装备悬浮坐标
GARDEN_CLICK_POS = (1400, 620)# F2 洗词按钮坐标
TEMPLATES_DIR = 'Templates'
DELAY = 0.04
MOUSE_MOVE_DELAY = 0.06
# ======================================================

# 全局退出标记
exit_flag = False

def get_cursor_pos():
    return win32api.GetCursorPos()

def move_mouse(x, y):
    win32api.SetCursorPos((x, y))
    sleep(MOUSE_MOVE_DELAY)

def pos_click(x, y):
    move_mouse(x, y)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
    sleep(0.02)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
    sleep(DELAY)

def send_copy_singal():
    sleep(0.01)
    win32api.keybd_event(17, 0, 0, 0)
    win32api.keybd_event(67, 0, 0, 0)
    sleep(0.01)
    win32api.keybd_event(17, 0, win32con.KEYEVENTF_KEYUP, 0)
    win32api.keybd_event(67, 0, win32con.KEYEVENTF_KEYUP, 0)

def safe_paste():
    got_data = False
    while not got_data and not exit_flag:
        try:
            win32clipboard.OpenClipboard()
            data = win32clipboard.GetClipboardData(win32clipboard.CF_UNICODETEXT)
            win32clipboard.CloseClipboard()
            got_data = True
        except Exception:
            pass
    return data if not exit_flag else ""

def safe_clear():
    clear = False
    while not clear and not exit_flag:
        try:
            win32clipboard.OpenClipboard()
            win32clipboard.SetClipboardText('')
            win32clipboard.CloseClipboard()
            clear = True
        except Exception:
            pass

def load_template():
    print('')
    print('# -------------------------- #')
    print('加载 Craft 模板 ...')
    if os.path.exists(TEMPLATES_DIR):
        templates = [_ for _ in os.listdir(TEMPLATES_DIR) if _.endswith('.py')]
        dictionary = {}
        for fidx, file in enumerate(templates):
            dictionary[fidx + 1] = str(file).replace('.py', '')
            print(f"{fidx + 1}. {str(file).replace('.py', '')}")
        print('# -------------------------- #')
        print('')
        selected = input(f'Select Craft Template [1 - {len(templates)}]: ')
        try:
            selected = int(selected)
            if 1 <= selected <= len(templates):
                print(f'\nLoading {dictionary[selected]}')
                sys.path.append(os.getcwd())
                return importlib.import_module(f'{TEMPLATES_DIR}.{dictionary[selected]}')
            else:
                raise Exception('Index Out Of Range.')
        except Exception as e:
            print(e)
            win32gui.MessageBox(0, "模板库文件读取失败", "Error", 0)
    else:
        win32gui.MessageBox(0, "模板库文件不存在", "Error", 0)

class Worker:
    def __init__(self) -> None:
        self.fever_mode = False
        self.last_info = ''
        self.filter_func = None
        self.auto_thread = None

    def roll(self):
        if exit_flag:
            return
        safe_clear()
        move_mouse(*TOOLTIP_POS)
        send_copy_singal()
        sleep(DELAY)
        item_info = safe_paste()
        if item_info == self.last_info or item_info.strip() == '':
            print('❌ 通货用完或未读到装备')
            self.fever_mode = False
            self.last_info = ''
            return
        if self.filter_func(item_info):
            print('✅ 装备词条达标，停止刷新')
            self.fever_mode = False
            self.last_info = ''
            return
        else:
            print(f'❌ 垃圾词条，执行花园洗词点击 {GARDEN_CLICK_POS}', end="\r")
            pos_click(*GARDEN_CLICK_POS)
        self.last_info = item_info

    def auto_loop(self):
        while self.fever_mode and not exit_flag:
            self.roll()
            sleep(DELAY * 2)

worker = Worker()
listener = None

def onpress_callback(key):
    global TOOLTIP_POS, GARDEN_CLICK_POS, exit_flag, listener
    try:
        # ESC 一键退出程序（唯一正常退出快捷键）
        if key == keyboard.Key.esc:
            print("\nESC 按下，程序退出")
            exit_flag = True
            worker.fever_mode = False
            if listener:
                listener.stop()
            return False

        # F1 记录装备坐标
        if key == keyboard.Key.f1:
            x, y = get_cursor_pos()
            TOOLTIP_POS = (x, y)
            print(f'【F1 已保存装备Tooltip坐标】TOOLTIP_POS = {TOOLTIP_POS}')
        # F2 记录洗词坐标
        elif key == keyboard.Key.f2:
            x, y = get_cursor_pos()
            GARDEN_CLICK_POS = (x, y)
            print(f'【F2 已保存花园洗词坐标】GARDEN_CLICK_POS = {GARDEN_CLICK_POS}')
        # 空格单次洗装备
        elif key == keyboard.Key.space:
            worker.roll()
    except Exception as e:
        print('按键捕获异常:', e)

def onrelease_callback(key):
    try:
        if key == keyboard.Key.caps_lock:
            if worker.fever_mode:
                worker.fever_mode = False
                print('\n🛑 自动花园洗词条 已关闭')
            else:
                worker.fever_mode = True
                worker.last_info = ''
                print('\n▶️ 开启花园全自动洗词条，CapsLock再次关闭')
                sleep(0.5)
                worker.auto_thread = threading.Thread(target=worker.auto_loop, daemon=True)
                worker.auto_thread.start()
    except Exception as e:
        print('释放按键异常:', e)

if __name__ == "__main__":
    print('==== POE 花园定点洗词条工具 ====')
    print(f'当前装备Tooltip坐标: {TOOLTIP_POS}')
    print(f'当前花园刷新坐标: {GARDEN_CLICK_POS}')
    print('F1 = 记录鼠标当前位置为装备读取坐标')
    print('F2 = 记录鼠标当前位置为花园洗词点击坐标')
    print('空格 = 单次洗装备')
    print('CapsLock = 开启/关闭全自动循环')
    print('ESC = 唯一退出程序快捷键')
    print('================================')
    template = load_template()
    worker.filter_func = template.filter

    # 启动键盘监听
    listener = keyboard.Listener(on_press=onpress_callback, on_release=onrelease_callback, suppress=False)
    listener.start()

    # 捕获控制台Ctrl+C，静默退出不抛报错
    try:
        while not exit_flag:
            sleep(0.2)
    except KeyboardInterrupt:
        print("\n检测到控制台 Ctrl+C，直接关闭程序")
    finally:
        exit_flag = True
        worker.fever_mode = False
        if listener.running:
            listener.stop()
        print("程序正常退出")