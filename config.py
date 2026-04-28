"""
DeepSeek 配置与全局常量
"""

import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com"
)

DEFAULT_MODEL = "deepseek-chat"
DEFAULT_TEMPERATURE = 0.3


def llm_call(system: str, user: str, temperature: float = DEFAULT_TEMPERATURE, max_tokens: int = 2000) -> str:
    """统一 LLM 调用入口"""
    response = client.chat.completions.create(
        model=DEFAULT_MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user}
        ],
        temperature=temperature,
        max_tokens=max_tokens
    )
    return response.choices[0].message.content


# 消费分类体系
CATEGORIES = {
    "餐饮":     ["美团", "饿了么", "麦当劳", "肯德基", "星巴克", "餐厅", "外卖", "饭", "食堂", "烧烤", "火锅", "咖啡"],
    "交通":     ["滴滴", "地铁", "公交", "加油", "停车", "高铁", "机票", "出租车", "打车", "共享单车", "ofo", "摩拜"],
    "购物":     ["淘宝", "京东", "拼多多", "超市", "便利店", "天猫", "唯品会", "苏宁", "沃尔玛", "家乐福", "7-11"],
    "娱乐":     ["电影", "KTV", "游戏", "Netflix", "爱奇艺", "腾讯视频", "优酷", "哔哩哔哩", "B站", "网易云", "ktv"],
    "医疗":     ["医院", "药店", "诊所", "体检", "药房", "卫生院"],
    "教育":     ["培训", "书籍", "课程", "学费", "教材", "网课", "新东方", "学而思"],
    "居住":     ["房租", "水电", "物业", "宽带", "燃气", "电费", "水费", "暖气"],
    "人情往来": ["转账", "红包", "礼金", "份子钱", "微信转账", "支付宝转账"],
    "收入":     ["工资", "薪资", "奖金", "报销", "退款", "返现", "收益", "分红", "利息"],
    "其他":     []
}

# 分类显示顺序（不含收入）
EXPENSE_CATEGORIES = ["餐饮", "交通", "购物", "娱乐", "医疗", "教育", "居住", "人情往来", "其他"]
ALL_CATEGORIES = EXPENSE_CATEGORIES + ["收入"]
