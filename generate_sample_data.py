"""生成模拟银行流水数据（运行一次即可）"""

import csv
import random
from datetime import date, timedelta

random.seed(42)

rows = []

def add(d, desc, amount, typ):
    rows.append({"date": str(d), "description": desc, "amount": amount, "type": typ})

# 三个月：2024-11, 2024-12, 2025-01
months = [
    (2024, 11),
    (2024, 12),
    (2025, 1),
]

for year, month in months:
    # 月初发工资
    rows.append({"date": f"{year}-{month:02d}-01", "description": f"{month}月工资", "amount": 15000.00, "type": "income"})

    # 固定支出
    rows.append({"date": f"{year}-{month:02d}-02", "description": "房租转账", "amount": -3000.00, "type": "expense"})
    rows.append({"date": f"{year}-{month:02d}-05", "description": "宽带费", "amount": -100.00, "type": "expense"})

    # 水电费（偶发）
    if month in [11, 1]:
        rows.append({"date": f"{year}-{month:02d}-08", "description": "电费", "amount": -120.00, "type": "expense"})
        rows.append({"date": f"{year}-{month:02d}-08", "description": "水费", "amount": -45.00, "type": "expense"})

    # 餐饮（每月约2300-2500，超预算2000）
    meal_merchants = ["美团外卖", "饿了么", "麦当劳", "肯德基", "星巴克咖啡", "餐厅聚餐", "便利店"]
    meal_total = 0
    target = 2300 + random.randint(0, 200)
    while meal_total < target:
        day = random.randint(1, 28)
        merchant = random.choice(meal_merchants)
        amt = round(random.uniform(15, 120), 2)
        if meal_total + amt > target + 50:
            break
        rows.append({"date": f"{year}-{month:02d}-{day:02d}", "description": merchant, "amount": -amt, "type": "expense"})
        meal_total += amt

    # 交通（月均约700）
    transport_merchants = ["滴滴出行", "地铁充值", "公交卡充值", "高铁票", "加油站"]
    transport_total = 0
    target_t = 650 + random.randint(0, 100)
    while transport_total < target_t:
        day = random.randint(1, 28)
        merchant = random.choice(transport_merchants)
        amt = round(random.uniform(10, 150), 2)
        if transport_total + amt > target_t + 50:
            break
        rows.append({"date": f"{year}-{month:02d}-{day:02d}", "description": merchant, "amount": -amt, "type": "expense"})
        transport_total += amt

    # 购物
    if month == 11:
        # 双十一
        rows.append({"date": "2024-11-11", "description": "淘宝购物双十一", "amount": -2340.00, "type": "expense"})
        rows.append({"date": "2024-11-11", "description": "京东双十一", "amount": -860.00, "type": "expense"})
        rows.append({"date": "2024-11-20", "description": "拼多多购物", "amount": -180.00, "type": "expense"})
        rows.append({"date": "2024-11-25", "description": "超市购物", "amount": -320.00, "type": "expense"})
    elif month == 12:
        rows.append({"date": "2024-12-10", "description": "淘宝购物", "amount": -560.00, "type": "expense"})
        rows.append({"date": "2024-12-18", "description": "超市购物", "amount": -280.00, "type": "expense"})
        rows.append({"date": "2024-12-24", "description": "京东购物", "amount": -420.00, "type": "expense"})
        rows.append({"date": "2024-12-28", "description": "便利店", "amount": -65.00, "type": "expense"})
    else:
        rows.append({"date": "2025-01-05", "description": "拼多多购物", "amount": -230.00, "type": "expense"})
        rows.append({"date": "2025-01-15", "description": "超市购物", "amount": -310.00, "type": "expense"})
        rows.append({"date": "2025-01-20", "description": "淘宝购物", "amount": -180.00, "type": "expense"})

    # 娱乐
    if month == 11:
        rows.append({"date": "2024-11-08", "description": "电影票", "amount": -80.00, "type": "expense"})
        rows.append({"date": "2024-11-15", "description": "爱奇艺会员", "amount": -25.00, "type": "expense"})
        rows.append({"date": "2024-11-22", "description": "腾讯视频会员", "amount": -30.00, "type": "expense"})
        rows.append({"date": "2024-11-29", "description": "KTV消费", "amount": -380.00, "type": "expense"})
    elif month == 12:
        # 超支严重
        rows.append({"date": "2024-12-05", "description": "游戏充值", "amount": -500.00, "type": "expense"})
        rows.append({"date": "2024-12-14", "description": "电影票", "amount": -160.00, "type": "expense"})
        rows.append({"date": "2024-12-21", "description": "KTV聚会", "amount": -420.00, "type": "expense"})
        rows.append({"date": "2024-12-28", "description": "Netflix会员", "amount": -70.00, "type": "expense"})
        rows.append({"date": "2024-12-30", "description": "哔哩哔哩大会员", "amount": -25.00, "type": "expense"})
    else:
        rows.append({"date": "2025-01-10", "description": "电影票", "amount": -90.00, "type": "expense"})
        rows.append({"date": "2025-01-18", "description": "爱奇艺会员", "amount": -25.00, "type": "expense"})
        rows.append({"date": "2025-01-25", "description": "网易云音乐", "amount": -15.00, "type": "expense"})

    # 医疗（偶发）
    if month == 11:
        rows.append({"date": "2024-11-12", "description": "药店购药", "amount": -68.00, "type": "expense"})
    if month == 1:
        rows.append({"date": "2025-01-08", "description": "诊所就诊", "amount": -150.00, "type": "expense"})
        rows.append({"date": "2025-01-09", "description": "药房", "amount": -45.00, "type": "expense"})

    # 教育
    if month == 11:
        rows.append({"date": "2024-11-16", "description": "网课费用", "amount": -299.00, "type": "expense"})
        rows.append({"date": "2024-11-20", "description": "书籍购买", "amount": -88.00, "type": "expense"})
    if month == 12:
        rows.append({"date": "2024-12-10", "description": "英语培训课程", "amount": -360.00, "type": "expense"})

    # 人情往来
    if month == 11:
        rows.append({"date": "2024-11-25", "description": "微信转账朋友", "amount": -200.00, "type": "expense"})
    if month == 12:
        rows.append({"date": "2024-12-20", "description": "婚礼份子钱转账", "amount": -600.00, "type": "expense"})
        rows.append({"date": "2024-12-31", "description": "红包发放", "amount": -100.00, "type": "expense"})
    if month == 1:
        rows.append({"date": "2025-01-28", "description": "春节红包", "amount": -300.00, "type": "expense"})
        rows.append({"date": "2025-01-30", "description": "亲戚礼金转账", "amount": -500.00, "type": "expense"})

    # 偶发收入
    if month == 11:
        rows.append({"date": "2024-11-18", "description": "出差报销", "amount": 800.00, "type": "income"})
    if month == 12:
        rows.append({"date": "2024-12-15", "description": "年终奖", "amount": 5000.00, "type": "income"})
    if month == 1:
        rows.append({"date": "2025-01-20", "description": "淘宝退款", "amount": 135.00, "type": "income"})

# 排序
rows.sort(key=lambda x: x["date"])

with open("E:/claude/personal_cfo/data/sample_transactions.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["date", "description", "amount", "type"])
    writer.writeheader()
    writer.writerows(rows)

print(f"生成 {len(rows)} 笔模拟交易数据")
