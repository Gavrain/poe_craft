import re

def filter(item: str) -> bool:
    # 配置阈值，自己修改
    min_dot_dmg = 40   # 持续伤害加成最低值
    min_hp = 200         # 最大生命最低值

    # 正则匹配：+数字% 持续伤害加成
    dot_pattern = r"\+(\d+)% 持续伤害加成"
    # 正则匹配：+数字 最大生命
    hp_pattern = r"\+(\d+) 最大生命"

    # 提取持续伤害数值列表
    dot_match = re.search(dot_pattern, item)
    has_dot = False
    dot_val = 0
    if not dot_match:
        return dot_match
    dot_val = int(dot_match.group(1))
    has_dot = dot_val >= min_dot_dmg

    # 提取最大生命数值列表
    hp_match = re.search(hp_pattern, item)
    has_hp = False
    hp_val = 0
    if not hp_match:
        return hp_match
    hp_val = int(hp_match.group(1))
    has_hp = hp_val >= min_hp
    print(f"持续伤害：{dot_val}，最大生命：{hp_val}")
    # 两个词条都存在且数值达标才合格
    result = has_dot and has_hp
    return result