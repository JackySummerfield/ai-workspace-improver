import importlib.util
import sys
import unittest
from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "scripts" / "validate_review_report.py"
SPEC = importlib.util.spec_from_file_location("validate_review_report", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


VALID = """## 一句话结论

最重要的是修复一个仍然开放的 Skill 问题。

## 本期最值得关注

### R-01 — 减少重复提问

- 发生了什么：用户被重复询问。
- 为什么重要：规划耗时过长。
- 证据：session abc；当前 Skill。
- 当前状态：OPEN
- 建议：限制默认问题数量。
- 不处理的影响：继续浪费时间。
- Todo 去向：AI review follow-up。

## 准备写入 Todo

- R-01

## 技术附录

- 会话覆盖正常。
"""


class ReviewQualityTests(unittest.TestCase):
    def test_valid_report_passes(self):
        self.assertEqual(MODULE.validate_report(VALID), [])

    def test_missing_context_and_jargon_fail(self):
        broken = VALID.replace("- 为什么重要：规划耗时过长。\n", "").replace("最重要的是", "deterministic 检查显示")
        errors = MODULE.validate_report(broken)
        self.assertTrue(any("为什么重要" in item for item in errors))
        self.assertTrue(any("deterministic" in item for item in errors))


if __name__ == "__main__":
    unittest.main()
