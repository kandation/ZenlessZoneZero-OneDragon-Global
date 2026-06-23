"""Generate Thai .po translation files.

Rules:
- ui module: ConfigItem.label and gt() UI literals; display only, never config values.
- game module: OCR matching; unverified entries keep msgstr=msgid (upstream Chinese keys).
- Manual overrides: MANUAL_UI_TH / MANUAL_GAME_TH.
"""
# ruff: noqa: E402
from __future__ import annotations

import sys
from pathlib import Path

# Setup: tools\setup_uv.bat  (installs .install\uv, .venv, sync deps)
# Build:  tools\i18n_build.bat
_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
if str(_ROOT / 'src') not in sys.path:
    sys.path.insert(0, str(_ROOT / 'src'))

import polib

from one_dragon.utils import os_utils
from tools.ai_th_cache import load_ai_ui_th
from tools.extract_i18n_strings import extract_i18n_strings
from tools.manual_ui_th_bulk import MANUAL_UI_TH_BULK
from tools.manual_ui_th_report_fixes import LITERAL_TH, MSGID_TH

# Hand-reviewed Thai UI strings (override en.po)
MANUAL_UI_TH: dict[str, str] = {
    "ZenlessZoneZero": "Zenless Zone Zero",
    "ZenlessZoneZero-OneDragon": "Zenless Zone Zero OneDragon",
    "ZenlessZoneZero-OneDragon-installer": "ตัวติดตั้ง Zenless Zone Zero OneDragon",
    "设置": "ตั้งค่า",
    "语言": "ภาษา",
    "语言切换": "เปลี่ยนภาษา",
    "语言切换成功，需要重启应用程序以生效": "เปลี่ยนภาษาสำเร็จ กรุณารีสตาร์ทแอปเพื่อให้มีผล",
    "界面语言": "ภาษาอินเทอร์เฟซ",
    "外观": "ธีม",
    "Thai": "ภาษาไทย",
    "跟随系统": "ตามระบบ",
    "当前账户设置": "ตั้งค่าบัญชีปัจจุบัน",
    "游戏基础": "พื้นฐานเกม",
    "游戏按键": "ปุ่มเกม",
    "手柄按键": "ปุ่มจอย",
    "脚本按键": "ปุ่มสคริปต์",
    "启动参数": "พารามิเตอร์เริ่มเกม",
    "代理人皮肤": "ชุดตัวละคร",
    "语言已切换成功": "เปลี่ยนภาษาสำเร็จ",
    "提示": "แจ้งเตือน",
    "立即重启": "รีสตาร์ททันที",
    "稍后重启": "รีสตาร์ทภายหลัง",
    "开": "เปิด",
    "关": "ปิด",
    "请按键": "กดปุ่ม",
    "启动一条龙": "เริ่ม OneDragon",
    "开始运行": "เริ่มทำงาน",
    "停止运行": "หยุดทำงาน",
    "游戏截图": "จับภาพเกม",
    "确认": "ยืนยัน",
    "取消": "ยกเลิก",
    "浏览": "เรียกดู",
    "选择": "เลือก",
    "重置": "รีเซ็ต",
    "删除": "ลบ",
    "保存": "บันทึก",
    "确定": "ตกลง",
    "运行记录": "บันทึกการรัน",
    "挑战配置": "ตั้งค่าความท้าทาย",
    "游戏路径": "เส้นทางเกม",
    "游戏区服": "เซิร์ฟเวอร์เกม",
    "账号": "บัญชี",
    "密码": "รหัสผ่าน",
    "输入方式": "วิธีป้อนข้อมูล",
    "切换HDR状态": "สลับสถานะ HDR",
    "启用HDR": "เปิด HDR",
    "禁用HDR": "ปิด HDR",
    "窗口尺寸": "ขนาดหน้าต่าง",
    "全屏": "เต็มจอ",
    "无边框窗口": "หน้าต่างไร้ขอบ",
    "显示器序号": "ลำดับจอภาพ",
    "高级参数": "พารามิเตอร์ขั้นสูง",
    "普通攻击": "โจมตีปกติ",
    "闪避": "หลบหลีก",
    "角色切换-下一个": "สลับตัวละคร - ถัดไป",
    "角色切换-上一个": "สลับตัวละคร - ก่อนหน้า",
    "特殊攻击": "โจมตีพิเศษ",
    "终结技": "ท่าไมตตาย",
    "交互": "โต้ตอบ",
    "连携技-左": "Chain Attack - ซ้าย",
    "连携技-右": "Chain Attack - ขวา",
    "连携技-取消": "Chain Attack - ยกเลิก",
    "移动-前": "เคลื่อนที่ - หน้า",
    "移动-后": "เคลื่อนที่ - หลัง",
    "移动-左": "เคลื่อนที่ - ซ้าย",
    "移动-右": "เคลื่อนที่ - ขวา",
    "锁定敌人": "ล็อกศัตรู",
    "手柄类型": "ประเภทจอย",
    "单次按键持续时间(秒)": "ระยะเวลากดปุ่มครั้งเดียว (วินาที)",
    "界面主题": "ธีมอินเทอร์เฟซ",
    "主页公告": "ประกาศหน้าแรก",
    "版本海报": "โปสเตอร์เวอร์ชัน",
    "静态背景": "พื้นหลังแบบคงที่",
    "动态背景": "พื้นหลังแบบเคลื่อนไหว",
    "自定义主页背景": "พื้นหลังหน้าแรกแบบกำหนดเอง",
    "仪表盘": "แดชบอร์ด",
    "一条龙": "OneDragon",
    "游戏设置": "ตั้งค่าเกม",
    "其他设置": "ตั้งค่าอื่นๆ",
    "式舆防卫战": "Shiyu Defense",
    "预备编队": "ทีมสำรอง",
    "恶名狩猎计划": "Notorious Hunt",
    "杂项任务": "ภารกิจเบ็ดเตล็ด",
    "咖啡计划": "แผนกาแฟ",
    "源配置": "ตั้งค่าแหล่งที่มา",
    "吃拉面": "กินราเมน",
    "模拟按键": "จำลองปุ่ม",
    "等待大世界画面": "รอหน้าจอโลกเปิด",
    "传送": "เทเลพอร์ต",
    "前往菜单": "ไปเมนู",
    "进入 HDD 副本": "เข้าดันgeons HDD",
    "开始街机游戏": "เริ่มเกมอาร์เคด",
    "进入游戏": "เข้าเกม",
    "切换账号": "สลับบัญชี",
    "打开游戏": "เปิดเกม",
    "打开并登录游戏": "เปิดและล็อกอินเกม",
    "恢复HDR": "คืนค่า HDR",
    "蛇对蛇自杀": "Snake vs Snake ฆ่าตัวตาย",
    "选择预备编队": "เลือกทีมสำรอง",
    "选择分类": "เลือกหมวดหมู่",
    "选择Tab": "เลือกแท็บ",
    "打开快捷手册": "เปิดคู่มือด่วน",
    "返回大世界": "กลับโลกเปิด",
    "开始录制": "เริ่มบันทึก",
    "使用默认队伍名称出现错选时 可更改名字解决": "หากเลือกทีมผิดเมื่อใช้ชื่อทีมเริ่มต้น ให้เปลี่ยนชื่อเพื่อแก้ไข",
    "本页代理人可在游戏助手中自动识别，设置仅作用于避免式舆防卫战选择配队冲突": "ตัวละครในหน้านี้จะถูกจดจำอัตโนมัติใน Game Assistant การตั้งค่านี้ใช้เพื่อหลีกเลี่ยงการชนกันของทีมใน Shiyu Defense เท่านั้น",
    "！设置皮肤以正常使用自动战斗功能 ！": "! ตั้งค่า skin เพื่อใช้งาน Auto Battle อย่างถูกต้อง !",
    "切换 HDR 状态": "สลับสถานะ HDR",
    "仅影响手动启动游戏，一条龙启动游戏会自动禁用 HDR": "มีผลเฉพาะการเปิดเกมด้วยตนเอง OneDragon จะปิด HDR อัตโนมัติเมื่อเปิดเกม",
    "匹配所有可能的皮肤": "จับคู่ skin ที่เป็นไปได้ทั้งหมด",
    "影像店代理人-1": "ตัวละครร้านวิดีโอ-1",
    "影像店代理人-2": "ตัวละครร้านวิดีโอ-2",
    "驱动盘拆解等级": "ระดับการแยก Drive Disc",
    "全部已弃置": "ทิ้งทั้งหมดแล้ว",
    "剧变节点 重置运行记录": "Critical Node รีเซ็ตบันทึกการรัน",
    "资源下载": "ดาวน์โหลดทรัพยากร",
    "下载说明": "คำอธิบายการดาวน์โหลด",
    "下载失败时 请尝试到「脚本环境」更改网络代理": "หากดาวน์โหลดล้มเหลว ลองเปลี่ยนพร็อกซีเครือข่ายใน「สภาพแวดล้อมสคริปต์」",
    "OCR识别": "OCR",
    "闪光识别": "ตรวจจับ Flash",
    "空洞格子识别": "ตรวจจับช่อง Hollow",
    "迷失之地识别": "ตรวจจับ Lost Void",
    "咖啡选择": "เลือกกาแฟ",
    "喝后挑战": "ท้าทายหลังดื่ม",
    "体力计划外的数量": "จำนวนนอกแผนพลังงาน",
    "自动战斗": "Auto Battle",
    "结束后运行体力计划": "รันแผนพลังงานหลังจบ",
    "指令配置": "ตั้งค่าคำสั่ง",
    "循环指令": "คำสั่งวนซ้ำ",
    "调试": "ดีบัก",
    "自定义通知标题": "หัวข้อแจ้งเตือนแบบกำหนดเอง",
    "通知中附带图片": "แนบรูปในการแจ้งเตือน",
    "测试通知": "ทดสอบการแจ้งเตือน",
    "通知方式": "วิธีแจ้งเตือน",
    "邮箱服务选择": "เลือกบริการอีเมล",
    "挑战副本": "ดันgeons ท้าทาย",
    "每周进入次数": "จำนวนครั้งต่อสัปดาห์",
    "每天进入次数": "จำนวนครั้งต่อวัน",
    "配置名称": "ชื่อการตั้งค่า",
    "银行UP编队": "ทีม Bank UP",
    "邦布商人策略": "กลยุทธ์พ่อค้า Bangboo",
    "买齐买净": "ซื้อให้ครบ",
    "血量阈值": "เกณฑ์เลือด",
    "识别鸣徽关键词": "คำสำคัญ Signal สำหรับจดจำ",
    "第一优先级刷新次数": "จำนวนรีเฟรชลำดับความสำคัญที่ 1",
    "第二优先级刷新次数": "จำนวนรีเฟรชลำดับความสำคัญที่ 2",
    "当前": "ปัจจุบัน",
    "选择你的 ZenlessZoneZero.exe": "เลือก ZenlessZoneZero.exe ของคุณ",
    "我知道了": "เข้าใจแล้ว",
    "请选择安装路径": "กรุณาเลือกเส้นทางติดตั้ง",
    "选择安装路径...": "เลือกเส้นทางติดตั้ง...",
    "配置源": "แหล่งการตั้งค่า",
    "地区选择": "เลือกภูมิภาค",
    "确认配置": "ยืนยันการตั้งค่า",
    "代码仓库": "ที่เก็บโค้ด",
    "环境下载源": "แหล่งดาวน์โหลดสภาพแวดล้อม",
    "Python下载源": "แหล่งดาวน์โหลด Python",
    "Pip源": "แหล่ง Pip",
    "代理类型": "ประเภทพร็อกซี",
    "代理地址": "ที่อยู่พร็อกซี",
    "欢迎使用绝区零一条龙": "ยินดีต้อนรับสู่ Zenless Zone Zero OneDragon",
    "欢迎使用一条龙": "ยินดีต้อนรับสู่ OneDragon",
    "未选择模型": "ยังไม่ได้เลือกโมเดล",
    "检查中": "กำลังตรวจสอบ",
    "已下载": "ดาวน์โหลดแล้ว",
    "下载中": "กำลังดาวน์โหลด",
    "未选择": "ยังไม่ได้เลือก",
    "请选择一条配置进行下载。": "กรุณาเลือกการตั้งค่าหนึ่งรายการเพื่อดาวน์โหลด",
    "错误": "ข้อผิดพลาด",
    "下载链接无法构建，战斗 ID 为 None": "ไม่สามารถสร้างลิงก์ดาวน์โหลดได้ Battle ID เป็น None",
    "成功": "สำเร็จ",
    "文件已下载并保存到": "ดาวน์โหลดไฟล์และบันทึกไว้ที่",
    "下载失败": "ดาวน์โหลดล้มเหลว",
    "下载过程中出错": "เกิดข้อผิดพลาดระหว่างดาวน์โหลด",
    "状态检查中...": "กำลังตรวจสอบสถานะ...",
    "未选择图片": "ยังไม่ได้เลือกรูปภาพ",
    "嘻嘻~": "ฮihi~",
    "密码不对哦~": "รหัสผ่านไม่ถูกต้อง~",
    "再试试吧": "ลองอีกครั้ง",
    "使用此功能需要密码哦~": "ต้องใช้รหัสผ่านเพื่อใช้ฟีเจอร์นี้~",
    "快速开始": "เริ่มต้นอย่างรวดเร็ว",
    "自助排障": "แก้ปัญหาด้วยตนเอง",
    "开源地址": "ที่อยู่ Open Source",
    "已运行次数": "จำนวนครั้งที่รันแล้ว",
    "计划次数": "จำนวนครั้งตามแผน",
    "启用": "เปิดใช้งาน",
    "登录": "ล็อกอิน",
    "账户列表": "รายการบัญชี",
    "新增": "เพิ่ม",
    "上次运行": "รันล่าสุด",
    "未配置Git": "ยังไม่ได้ตั้งค่า Git",
    "未同步代码": "ยังไม่ได้ซิงค์โค้ด",
    "当前分支": "สาขาปัจจุบัน",
    "建议分支": "สาขาที่แนะนำ",
    "不自动同步": "ไม่ซิงค์อัตโนมัติ",
    "已同步代码": "ซิงค์โค้ดแล้ว",
    "更新后需重启脚本生效。如不能运行，尝试使用安装器更新运行依赖，或更新安装器": "ต้องรีสตาร์ทสคริปต์หลังอัปเดต หากรันไม่ได้ ลองอัปเดต dependencies ด้วยตัวติดตั้ง หรืออัปเดตตัวติดตั้ง",
    "安装指南": "คู่มือการติดตั้ง",
    "基础": "พื้นฐาน",
    "调试模式": "โหมดดีบัก",
    "正常无需开启": "ปกติไม่จำเป็นต้องเปิด",
    "复制截图到剪贴板": "คัดลอกภาพจับหน้าจอไปคลิปบอร์ด",
    "按下截图按键时，自动将截图复制到剪贴板": "คัดลอกภาพจับหน้าจอไปคลิปบอร์ดอัตโนมัติเมื่อกดปุ่มจับภาพ",
    "Git相关": "เกี่ยวกับ Git",
    "会把推送最终结果通知到这个地址上": "จะแจ้งผลลัพธ์การ push สุดท้ายไปที่อยู่นี้",
    "好友令牌或用户ID": "Friend Token หรือ User ID",
    "微信公众号：好友令牌；企业微信：用户ID": "WeChat Official Account: Friend Token; Enterprise WeChat: User ID",
    "用户令牌": "User Token",
    "请输入用户令牌": "กรุณาใส่ User Token",
    "消息接收者": "ผู้รับข้อความ",
    "请输入消息接收者": "กรุณาใส่ผู้รับข้อความ",
    "调用版本": "เวอร์ชัน API",
    "可选": "ไม่บังคับ",
    "请输入 Qmsg 酱的 QMSG_KEY": "กรุณาใส่ QMSG_KEY ของ Qmsg",
    "请输入 Qmsg 酱的 QMSG_TYPE": "กรุณาใส่ QMSG_TYPE ของ Qmsg",
    "企业微信代理地址": "ที่อยู่พร็อกซี Enterprise WeChat",
    "所有信息都明文保存在本地": "ข้อมูลทั้งหมดถูกบันทึกในเครื่องแบบ plain text",
    "请自行妥善管理": "กรุณาจัดการอย่างระมัดระวังด้วยตนเอง",
    "版本活动海报持续整个版本": "โปสเตอร์กิจกรรมเวอร์ชันจะแสดงตลอดทั้งเวอร์ชัน",
    "关闭后仅用本地图片": "เมื่อปิดจะใช้เฉพาะรูปในเครื่อง",
    "设置后重启脚本生效": "ต้องรีสตาร์ทสคริปต์เพื่อให้มีผล",
    "浅色": "สว่าง",
    "深色": "มืด",
    "无": "ไม่มี",
    "键盘输入": "ป้อนด้วยคีย์บอร์ด",
    "剪贴板": "คลิปบอร์ด",
    "窗口化": "หน้าต่าง",
    "键鼠": "คีย์บอร์ดและเมาส์",
    "菜单": "เมนู",
    "地图": "แผนที่",
    "小地图": "มินิแมป",
    "快捷手册": "คู่มือด่วน",
    "功能导览": "เมนูฟังก์ชัน",
    "游戏内配队": "ทีมในเกม",
    "默认": "ค่าเริ่มต้น",
    "自定义": "กำหนดเอง",
    "全部": "ทั้งหมด",
    "第一个": "อันแรก",
    "最后一个": "อันสุดท้าย",
    "不使用": "ไม่ใช้",
    "稳定版": "Stable",
    "测试版": "Beta",
    "项待配置": "รายการรอตั้งค่า",
    # zzz_od application names (APP_NAME in *_const.py) — shown in OneDragon app list
    "一条龙": "OneDragon",
    "锄大地": "World Patrol",
    "咖啡店": "ร้านกาแฟ",
    "体力刷本": "ฟาร์มพลังงาน",
    "刮刮卡": "บัตรขูด",
    "迷失之地": "Lost Void",
    "枯萎之都": "Withered Domain",
    "恶名狩猎": "Notorious Hunt",
    "式舆防卫战": "Shiyu Defense",
    "自动战斗": "Auto Battle",
    "闪避助手": "ผู้ช่วยหลบหลีก",
    "委托助手": "ผู้ช่วยภารกิจ",
    "兑换码": "รหัสแลก",
    "随便观": "Suibian Temple",
    "通知": "การแจ้งเตือน",
    "邮件": "อีเมล",
    "情报板": "กระดานข่าวกรอง",
    "驱动盘拆解": "แยก Drive Disc",
    "录像店营业": "เปิดร้านวิดีโอ",
    "丽都城募": "City Fund",
    "卦象集录": "รวม Trigram",
    "活跃度奖励": "รางวัลความกระตือรือร้น",
    "真·拿命验收": "Life on Line",
    "丽都周纪 (领奖励)": "Ridu Weekly (รับรางวัล)",
    "预备编队角色识别": "จดจำตัวละครทีมสำรอง",
    "鼠标灵敏度检测": "ตรวจความไวเมาส์",
    "闪避截图": "จับภาพหลบหลีก",
    "指令调试": "ดีบักคำสั่ง",
    "编辑路线操作": "แก้ไขการทำงานเส้นทาง",
    "序号": "ลำดับ",
    "操作类型": "ประเภทการทำงาน",
    "数据1": "ข้อมูล 1",
    "数据2": "ข้อมูล 2",
    "添加操作": "เพิ่มการทำงาน",
    "删除选中": "ลบที่เลือก",
    "当前区域可用路线": "เส้นทางที่ใช้ได้ในพื้นที่ปัจจุบัน",
    "有新版本啦": "มีเวอร์ชันใหม่",
    "稍安勿躁~": "รอสักครู่~",
    "有新模型啦": "มีโมเดลใหม่",
    "到[设置-资源下载]更新吧~": "ไปอัปเดตที่ [ตั้งค่า-ดาวน์โหลดทรัพยากร]~",
    "有新启动器啦": "มีตัวเปิดเกมใหม่",
    "背景已更新": "อัปเดตพื้นหลังแล้ว",
    "新的背景已成功应用": "ใช้พื้นหลังใหม่สำเร็จ",
    "代码已是最新版本": "โค้ดเป็นเวอร์ชันล่าสุดแล้ว",
    "Enjoy it & have fun!": "Enjoy it & have fun!",
    "发现 %s 个非默认组应用, %s 个默认组应用, %s 个失败": (
        "พบแอปกลุ่มไม่ใช่ค่าเริ่มต้น %s รายการ, กลุ่มค่าเริ่มต้น %s รายการ, ล้มเหลว %s รายการ"
    ),
}


def get_merged_ui_th() -> dict[str, str]:
    """Priority: audit report fixes > hand-reviewed > bulk > AI cache."""
    merged: dict[str, str] = {}
    merged.update(load_ai_ui_th())
    merged.update(MANUAL_UI_TH_BULK)
    merged.update(MANUAL_UI_TH)
    merged.update(LITERAL_TH)
    merged.update(MSGID_TH)
    return merged


MANUAL_UI_TH.update(MANUAL_UI_TH_BULK)

# OCR strings verified against the Thai game client; others pass through unchanged
MANUAL_GAME_TH: dict[str, str] = {
    "NEW!": "NEW!",
    "确定": "ตกลง",
    "选择": "เลือก",
    "前往": "ไป",
    "购买": "ซื้อ",
    "快捷手册": "คู่มือด่วน",
}


def _load_po_dict(model: str, lang: str) -> dict[str, str]:
    base_dir = Path(os_utils.get_path_under_work_dir('assets', 'text'))
    po_path = base_dir / model / f'{lang}.po'
    if not po_path.exists():
        return {}
    return {entry.msgid: entry.msgstr for entry in polib.pofile(str(po_path)) if entry.msgid}


def _resolve_ui(msgid: str, manual: dict[str, str], en_map: dict[str, str]) -> tuple[str, str]:
    """Return (msgstr, source_tag)."""
    if msgid in manual:
        return manual[msgid], 'manual'
    if msgid in en_map and en_map[msgid]:
        return en_map[msgid], 'en_fallback'
    return msgid, 'msgid_fallback'


def _resolve_game(msgid: str, manual: dict[str, str]) -> tuple[str, str]:
    if msgid in manual:
        return manual[msgid], 'manual'
    return msgid, 'pass_through'


def _write_po(model: str, entries: dict[str, str]) -> Path:
    base_dir = Path(os_utils.get_path_under_work_dir('assets', 'text'))
    po = polib.POFile()
    po.metadata = {
        'Content-Type': 'text/plain; charset=UTF-8',
        'Content-Transfer-Encoding': '8bit',
        'Language': 'th',
    }
    for msgid in sorted(entries.keys()):
        po.append(polib.POEntry(msgid=msgid, msgstr=entries[msgid]))
    output_path = base_dir / model / 'th.po'
    po.save(str(output_path))
    return output_path


def generate_th_po_files() -> None:
    catalog = extract_i18n_strings()
    en_ui = _load_po_dict('ui', 'en')

    ui_entries: dict[str, str] = {}
    ui_stats = {'manual': 0, 'en_fallback': 0, 'msgid_fallback': 0}
    for msgid in sorted(catalog.ui_all):
        msgstr, tag = _resolve_ui(msgid, MANUAL_UI_TH, en_ui)
        ui_entries[msgid] = msgstr
        ui_stats[tag] += 1

    game_entries: dict[str, str] = {}
    game_stats = {'manual': 0, 'pass_through': 0}
    for msgid in sorted(catalog.game_all):
        msgstr, tag = _resolve_game(msgid, MANUAL_GAME_TH)
        game_entries[msgid] = msgstr
        game_stats[tag] += 1

    ui_path = _write_po('ui', ui_entries)
    game_path = _write_po('game', game_entries)

    print(f'Generated {ui_path} ({len(ui_entries)} entries)')
    print(f'  manual={ui_stats["manual"]}, en_fallback={ui_stats["en_fallback"]}, msgid_fallback={ui_stats["msgid_fallback"]}')
    print(f'Generated {game_path} ({len(game_entries)} entries)')
    print(f'  manual={game_stats["manual"]}, pass_through={game_stats["pass_through"]}')
    print('Note: game pass_through entries keep upstream msgid text for OCR safety.')
    print('Only MANUAL_GAME_TH entries are replaced with Thai.')


if __name__ == '__main__':
    generate_th_po_files()
