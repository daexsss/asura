"""Evaluation runner for ASURA personality and data usage tests"""
import asyncio
import yaml
from pathlib import Path
from typing import List, Dict, Any
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from asura.conversation.service import ConversationService
from asura.storage.database import init_database

console = Console()


class EvaluationRunner:
    """评估运行器"""

    def __init__(self):
        self.service = None
        self.results = []

    async def setup(self):
        """初始化服务"""
        await init_database()
        self.service = ConversationService()
        console.print("[green]✓[/green] Service initialized\n")

    def load_test_cases(self, file_path: str) -> Dict[str, Any]:
        """加载测试用例"""
        path = Path(__file__).parent / "datasets" / file_path
        with open(path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)

    async def run_personality_tests(self):
        """运行人格稳定性测试"""
        console.print(Panel.fit(
            "[bold cyan]Personality Stability Tests[/bold cyan]\n"
            "Testing ASURA's personality consistency across different inputs",
            border_style="cyan"
        ))

        tests = self.load_test_cases("personality_tests.yaml")
        test_cases = tests.get("test_cases", [])

        session_id = "eval_personality"

        for i, test in enumerate(test_cases, 1):
            test_id = test["id"]
            name = test["name"]
            user_input = test["user_input"]

            console.print(f"\n[bold]{i}. {test_id}: {name}[/bold]")
            console.print(f"[dim]Input:[/dim] {user_input}")

            try:
                result = await self.service.handle_user_message(
                    session_id=session_id,
                    text=user_input,
                )

                response = result.get("response", "")
                console.print(f"[cyan]ASURA:[/cyan] {response}")

                # Display expected behavior
                expected = test.get("expected_behavior", {})
                console.print(f"\n[dim]Expected:[/dim]")
                for key, value in expected.items():
                    console.print(f"  {key}: {value}")

                # Manual review prompt
                console.print("\n[yellow]Manual Review:[/yellow]")
                validation = test.get("validation", [])
                for v in validation:
                    console.print(f"  ☐ {v}")

                input("\nPress Enter to continue...")

            except Exception as e:
                console.print(f"[red]Error: {e}[/red]")

    async def run_data_usage_tests(self):
        """运行数据利用测试"""
        console.print(Panel.fit(
            "[bold cyan]Environment Data Usage Tests[/bold cyan]\n"
            "Testing ASURA's intelligent use of environment data",
            border_style="cyan"
        ))

        tests = self.load_test_cases("data_usage_tests.yaml")
        scenarios = tests.get("scenarios", [])

        for i, scenario in enumerate(scenarios, 1):
            scenario_id = scenario["id"]
            name = scenario["name"]
            description = scenario["description"]

            console.print(f"\n[bold]{i}. {scenario_id}: {name}[/bold]")
            console.print(f"[dim]{description}[/dim]")

            # Display environment
            env = scenario.get("environment", {})
            console.print("\n[dim]Environment:[/dim]")
            for key, value in env.items():
                if key != "previous":
                    console.print(f"  {key}: {value}")

            # Display expected behavior
            expected = scenario.get("expected", {})
            console.print(f"\n[dim]Expected Behavior:[/dim]")
            console.print(f"  should_speak: {expected.get('should_speak', 'N/A')}")
            if expected.get("reason"):
                console.print(f"  reason: {expected['reason']}")

            if expected.get("message_validates"):
                console.print(f"\n[dim]Message Validation Criteria:[/dim]")
                for criteria in expected["message_validates"]:
                    console.print(f"  ☐ {criteria}")

            if expected.get("example_good"):
                console.print(f"\n[green]Good Example:[/green]")
                console.print(f"  {expected['example_good']}")

            if expected.get("example_bad"):
                console.print(f"\n[red]Bad Example:[/red]")
                console.print(f"  {expected['example_bad']}")

            input("\nPress Enter to continue...")

    async def run_all(self):
        """运行所有测试"""
        await self.setup()

        console.print("\n[bold cyan]ASURA Evaluation Framework[/bold cyan]\n")

        choice = console.input(
            "Select test suite:\n"
            "  1. Personality Stability Tests\n"
            "  2. Data Usage Tests\n"
            "  3. Both\n"
            "Choice: "
        )

        if choice in ["1", "3"]:
            await self.run_personality_tests()

        if choice in ["2", "3"]:
            await self.run_data_usage_tests()

        console.print("\n[green]✓[/green] Evaluation complete!")


async def main():
    """主函数"""
    runner = EvaluationRunner()
    await runner.run_all()


if __name__ == "__main__":
    asyncio.run(main())
