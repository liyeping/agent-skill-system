#!/usr/bin/env python3
"""
Interactive Demo — Agent Skill System (v1.1 with LLM matching)

Demonstrates the full workflow:
1. Skill discovery from filesystem
2. Context-based matching (keyword + LLM fallback)
3. Skill loading for prompt injection

Usage:
    python examples/chat_demo.py                    # keyword-only mode
    python examples/chat_demo.py --llm              # keyword + mock LLM fallback
    python examples/chat_demo.py --llm --verbose    # full prompt injection
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from skill_core import SkillRegistry, SkillExecutor, LLMMatcher, mock_llm_call


SKILLS_DIR = Path(__file__).parent.parent / "skills"


def print_banner(use_llm: bool):
    mode = "🌐 混合匹配 (关键词 + LLM语义)" if use_llm else "🔤 纯关键词匹配"
    print("=" * 60)
    print("  🧠  Agent Skill System — Interactive Demo")
    print(f"  {mode}")
    print("=" * 60)
    print()
    if not use_llm:
        print("💡 提示：中文输入可能无法命中，试试 --llm 启用 LLM 语义匹配")
        print()
    print("输入任务描述，系统自动匹配最佳 Skill")
    print("命令: /list  /tags  /skills  /help  /quit")
    print()


def print_skill_list(registry: SkillRegistry):
    skills = registry.list_all()
    if not skills:
        print("(No skills loaded)")
        return

    print(f"\n📚 已加载 Skills ({len(skills)}):")
    print("-" * 50)
    for s in skills:
        fm = s.frontmatter
        tags_str = ", ".join(fm.tags) if fm.tags else "(none)"
        zh = fm.extras.get("description_zh", "")
        print(f"  🔹 {fm.name} (v{fm.version}, pri={fm.priority})")
        print(f"     EN: {fm.description[:70]}...")
        if zh:
            print(f"     ZH: {zh}")
        print(f"     Tags: {tags_str}")
        print()


def print_tags(registry: SkillRegistry):
    tags_skills = set()
    for s in registry.list_all():
        for t in s.frontmatter.tags:
            tags_skills.add(t)
    if not tags_skills:
        print("(No tags)")
        return
    print(f"\n🏷️  Tags ({len(tags_skills)}):")
    for tag in sorted(tags_skills):
        skills = registry.by_tag(tag)
        names = ", ".join(s.name for s in skills)
        print(f"  {tag}: {names}")
    print()


def print_help():
    print("""
命令:
  (直接输入)   — 输入任务描述，系统自动匹配 Skill
  /list        — 列出所有已加载 Skills（含中文描述）
  /tags        — 显示所有标签
  /skills      — 显示 Registry 统计
  /help        — 帮助
  /quit /exit  — 退出

匹配策略:
  关键词模式: 名称匹配 → Jaccard重叠 → 子串匹配 → Priority加成
  LLM模式:    关键词未命中时，用 LLM 做跨语言语义理解
""")


def handle_skill_match(executor, user_input: str, verbose: bool, use_llm: bool):
    strategy = "auto" if use_llm else "keyword"
    skill = executor.registry.match(user_input, strategy=strategy)

    if skill is None:
        print("\n❌ 未匹配到任何 Skill")
        if not use_llm:
            print("   💡 试试 --llm 启用语义匹配，或输入英文如 'review my code'")
        else:
            print("   尝试: '帮我审查代码'、'有个Bug需要排查'、'调研一下gRPC'")
        return

    fm = skill.frontmatter
    match_type = "🌐 LLM语义" if use_llm else "🔤 关键词"

    print(f"\n✅ 匹配成功 [{match_type}]: **{fm.name}**")
    print(f"   {fm.description}")
    if fm.extras.get("description_zh"):
        print(f"   📝 {fm.extras['description_zh']}")
    print(f"   Version: {fm.version}  |  Priority: {fm.priority}")
    if fm.tags:
        print(f"   Tags: {', '.join(fm.tags)}")
    if fm.requires:
        print(f"   依赖: {', '.join(fm.requires)}")

    # Show preview
    preview_lines = skill.body.strip().split("\n")[:5]
    print(f"\n📄 内容预览:")
    for line in preview_lines:
        print(f"   {line}")
    if len(skill.body.strip().split("\n")) > 5:
        print("   ...")

    if verbose:
        result = executor.load(skill)
        print(f"\n{'=' * 50}")
        print("📋 完整 Prompt Injection:")
        print(f"{'=' * 50}")
        print(result)
        print(f"{'=' * 50}")
    else:
        print(f"\n   (使用 --verbose 查看完整 Prompt Injection)")


def main():
    parser = argparse.ArgumentParser(description="Agent Skill System Demo")
    parser.add_argument("--llm", action="store_true",
                        help="Enable LLM-driven semantic matching (mock LLM)")
    parser.add_argument("--verbose", "-v", action="store_true",
                        help="Show full prompt injection output")
    parser.add_argument("--skills-dir", type=str, default=str(SKILLS_DIR),
                        help="Path to skills directory")
    args = parser.parse_args()

    registry = SkillRegistry()

    skills_dir = Path(args.skills_dir)
    if not skills_dir.exists():
        print(f"⚠️  Skills directory not found: {skills_dir}")
        return

    count = registry.discover(str(skills_dir))
    if count == 0:
        print("⚠️  未发现任何 Skill")
        return

    # Attach LLM matcher if requested
    if args.llm:
        llm_matcher = LLMMatcher(mock_llm_call)
        registry.attach_llm_matcher(llm_matcher)

    executor = SkillExecutor(registry)

    print_banner(args.llm)
    print_skill_list(registry)

    while True:
        try:
            user_input = input("\n💬 You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n👋 Goodbye!")
            break

        if not user_input:
            continue

        lower = user_input.lower()

        if lower in ("/quit", "/exit"):
            print("👋 Goodbye!")
            break
        elif lower == "/help":
            print_help()
        elif lower == "/list":
            print_skill_list(registry)
        elif lower == "/tags":
            print_tags(registry)
        elif lower == "/skills":
            stats = registry.stats()
            print(f"\n📊 Registry Stats:")
            print(f"   总计 Skills: {stats['total_skills']}")
            print(f"   总计 Tags: {stats['total_tags']}")
            print(f"   目录: {', '.join(stats['directories'])}")
            print()
        else:
            handle_skill_match(executor, user_input, args.verbose, args.llm)


if __name__ == "__main__":
    main()
