"""
CLI 入口
使用方式：
  python main.py --demo
  python main.py --csv your_bank.csv --budget data/budget_config.json
  python main.py --demo --output ./reports/
"""

import argparse
import io
import os
import sys

# Windows 控制台强制 UTF-8，避免中文/特殊字符乱码
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

# 添加项目根目录到 path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pipeline import PersonalCFOPipeline


def main():
    parser = argparse.ArgumentParser(description="个人CFO多Agent理财系统")
    parser.add_argument("--demo", action="store_true", help="使用内置模拟数据演示")
    parser.add_argument("--csv", type=str, help="银行流水 CSV 文件路径")
    parser.add_argument("--budget", type=str, default="data/budget_config.json", help="预算配置 JSON 路径")
    parser.add_argument("--output", type=str, default="./reports", help="报告输出目录")
    args = parser.parse_args()

    base_dir = os.path.dirname(os.path.abspath(__file__))

    if args.demo:
        csv_path = os.path.join(base_dir, "data", "sample_transactions.csv")
        budget_path = os.path.join(base_dir, args.budget)
    elif args.csv:
        csv_path = args.csv
        budget_path = args.budget if os.path.isabs(args.budget) else os.path.join(base_dir, args.budget)
    else:
        print("请指定 --demo 或 --csv <文件路径>")
        parser.print_help()
        sys.exit(1)

    if not os.path.exists(csv_path):
        print(f"错误：找不到文件 {csv_path}")
        sys.exit(1)

    output_dir = args.output if os.path.isabs(args.output) else os.path.join(base_dir, args.output)

    pipeline = PersonalCFOPipeline()
    pipeline.run(csv_path, budget_path, output_dir)


if __name__ == "__main__":
    main()
