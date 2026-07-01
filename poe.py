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
TOOLTIP_POS = (1100, 600)
GARDEN_CLICK_POS = (1400, 620)
TEMPLATES_DIR = 'Templates'
DELAY = 0.04
MOUSE_MOVE_DELAY = 0.06
RETRY_DELAY = 0.3    # 重试等待间隔
# ======================================================

exit_flag = False
in_work_status = False  # 唯一状态：是否在工作

def get_cursor_pos():
    return win32api.GetCursorPos()

def move_mouse(x, y):
    win32api.SetCursorPos((x, y))
    sleep(MOUSE_MOVE_DELAY)

def pos_click(x, y):
    move_mouse(x, y)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0,0,0,0)
    sleep(0.02)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0,0,0,0)
    sleep(DELAY)

def send_copy_singal():
    sleep(0.01)
    win32api.keybd_event(17, 0, 0, 0)
    win32api.keybd_event(67, 0, 0, 0)
    sleep(0.01)
    win32api.keybd_event(17, 0, win32con.KEYEVENTF_KEYUP, 0)
    win32api.keybd_event(67, 0, win32con.KEYEVENTF_KEYUP, 0)

def safe_paste():
    while not exit_flag:
        try:
            win32clipboard.OpenClipboard()
            data = win32clipboard.GetClipboardData(win32clipboard.CF_UNICODETEXT)
            win32clipboard.CloseClipboard()
            return data
        except:
            pass
    return ""

def safe_clear():
    while not exit_flag:
        try:
            win32clipboard.OpenClipboard()
            win32clipboard.SetClipboardText('')
            win32clipboard.CloseClipboard()
            return
        except:
            pass

class Worker:
    def __init__(self):
        self.fever_mode = False
        self.last_info = ''
        self.filter_func = None
        self.auto_thread = None

    def stop_auto(self):
        self.fever_mode = False
        self.last_info = ''

    def get_item_text(self):
        # 封装读取装备文本，统一流程
        safe_clear()
        move_mouse(*TOOLTIP_POS)
        send_copy_singal()
        sleep(DELAY)
        return safe_paste()

    def roll(self):
        if not in_work_status or exit_flag:
            return

        item_info = self.get_item_text()
        # 情况1：空内容，读取失败，重试一次
        if item_info.strip() == '':
            print('\n⚠️ 未读取到装备Tooltip，等待后重试一次')
            sleep(RETRY_DELAY)
            item_info = self.get_item_text()
            if item_info.strip() == '':
                print('\n❌ 重试后依旧无装备信息，停止自动')
                self.stop_auto()
                return
        # 情况2：词条无变化，通货不足，重试一次
        elif item_info == self.last_info:
            print('\n⚠️ 词条无变化，疑似通货耗尽，等待后重试一次')
            sleep(RETRY_DELAY)
            item_info = self.get_item_text()
            if item_info == self.last_info or item_info.strip() == '':
                print('\n❌ 重试后词条仍无变化，通货已用完，停止自动')
                self.stop_auto()
                return

        if self.filter_func(item_info):
            print('\n✅ 装备词条达标，停止刷新')
            self.stop_auto()
            return
        print(f'❌ 垃圾词条，执行花园洗词点击 {GARDEN_CLICK_POS}{" "*40}', end="\r")
        pos_click(*GARDEN_CLICK_POS)
        self.last_info = item_info

    def auto_loop(self):
        while self.fever_mode and in_work_status and not exit_flag:
            self.roll()
            sleep(DELAY * 2)

worker = Worker()
listener = None

def on_press(key):
    global in_work_status
    try:
        # 选择界面：所有键直接无视
        if not in_work_status:
            return

        # ESC：直接关闭工作状态，回到模板选择
        if key == keyboard.Key.esc:
            print("\n\n▶ 返回模板选择界面")
            worker.stop_auto()
            in_work_status = False
            return

        # 空格：单次洗词
        if key == keyboard.Key.space:
            worker.roll()
            return

        # F1 F2 保存坐标
        if key == keyboard.Key.f1:
            x, y = get_cursor_pos()
            global TOOLTIP_POS
            TOOLTIP_POS = (x, y)
            print(f'【F1 已保存】TOOLTIP_POS = {TOOLTIP_POS}')
            return
        if key == keyboard.Key.f2:
            x, y = get_cursor_pos()
            global GARDEN_CLICK_POS
            GARDEN_CLICK_POS = (x, y)
            print(f'【F2 已保存】GARDEN_CLICK_POS = {GARDEN_CLICK_POS}')
            return

    except Exception as e:
        pass

def on_release(key):
    try:
        if not in_work_status:
            return
        # 大写键切换自动
        if key == keyboard.Key.caps_lock:
            if worker.fever_mode:
                worker.stop_auto()
                print("\n🛑 自动关闭")
            else:
                worker.fever_mode = True
                worker.last_info = ''
                print("\n▶️ 自动开始")
                worker.auto_thread = threading.Thread(target=worker.auto_loop, daemon=True)
                worker.auto_thread.start()
    except:
        pass

def load_template():
    print('\n# -------------------------- #')
    print('加载 Craft 模板 ...')
    if not os.path.exists(TEMPLATES_DIR):
        win32gui.MessageBox(0, "Templates 不存在", "错误", 0)
        return False
    templates = [f for f in os.listdir(TEMPLATES_DIR) if f.endswith('.py')]
    for i, t in enumerate(templates):
        print(f"{i+1}. {t[:-3]}")
    print("0. 退出")
    print('# -------------------------- #')
    try:
        sel = int(input(f'选择 [0-{len(templates)}]: '))
        if sel == 0:
            return None
        if 1 <= sel <= len(templates):
            print(f"\nLoading {templates[sel-1][:-3]}")
            return importlib.import_module(f'Templates.{templates[sel-1][:-3]}')
    except:
        pass
    return False

# ===================== 主线程入口 =====================
if __name__ == "__main__":
    listener = keyboard.Listener(on_press=on_press, on_release=on_release)
    listener.start()

    print('==== POE 花园洗词工具 ====')
    print('工作状态：F1 F2 空格 CapsLock ESC')
    print('选择状态：所有按键无响应')
    print('输入0退出程序 / ESC返回模板选择')
    print('==========================')

    try:
        # 主线程循环选择模板
        while not exit_flag:
            template = load_template()
            if template is None:
                break
            if template is False:
                input("\n回车重试...")
                continue

            worker.filter_func = template.filter
            worker.stop_auto()
            in_work_status = True
            print("\n✅ 进入工作状态，可开始操作")

            # 占位休眠循环
            while in_work_status and not exit_flag:
                sleep(1)
    except KeyboardInterrupt:
        print("\n\n⚠️ 检测到控制台 Ctrl+C，准备退出程序")
    finally:
        # 统一收尾释放资源
        exit_flag = True
        worker.stop_auto()
        if listener.running:
            listener.stop()
        print("\n程序正常退出")