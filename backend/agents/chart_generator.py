import json
import structlog
from pathlib import Path
from agents.base_agent import BaseAgent

logger = structlog.get_logger()


class ChartGeneratorAgent(BaseAgent):
    name = "chart_generator"

    async def execute(self, state: dict) -> dict:
        report_data = state.get("report_data", {})
        chart_type = state.get("chart_type", "bar")  # bar, line, pie, scatter

        # Extract data points from research via LLM
        extract_prompt = f"""Extract numerical data and statistics from this research for a {chart_type} chart.

RESEARCH: {json.dumps(report_data, indent=2)[:2000]}

Return ONLY valid JSON in this format:
{{
  "title": "Chart title",
  "labels": ["label1", "label2", ...],
  "values": [10, 20, ...],
  "unit": "unit of measurement"
}}"""

        from config.settings import settings
        raw = await self.llm.generate(extract_prompt, model=settings.FAST_LLM_MODEL)

        try:
            # Extract JSON from response
            import re
            json_match = re.search(r'\{.*\}', raw, re.DOTALL)
            chart_data = json.loads(json_match.group()) if json_match else {}
        except Exception:
            chart_data = {
                "title": report_data.get("title", "Data"),
                "labels": ["Item 1", "Item 2", "Item 3"],
                "values": [30, 50, 20],
                "unit": "%"
            }

        # Generate chart image
        chart_path = await self._render_chart(chart_data, chart_type)

        state["chart_path"] = chart_path
        state["chart_data"] = chart_data
        return state

    async def _render_chart(self, data: dict, chart_type: str) -> str:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import uuid
        from config.settings import settings

        output_dir = Path(settings.MEDIA_STORAGE_PATH)
        output_dir.mkdir(parents=True, exist_ok=True)

        fig, ax = plt.subplots(figsize=(10, 6))
        labels = data.get("labels", [])
        values = data.get("values", [])
        title = data.get("title", "Chart")
        unit = data.get("unit", "")

        if chart_type == "bar":
            ax.bar(labels, values, color="#4F46E5")
        elif chart_type == "line":
            ax.plot(labels, values, marker="o", color="#4F46E5", linewidth=2)
        elif chart_type == "pie":
            ax.pie(values, labels=labels, autopct="%1.1f%%")
        else:
            ax.bar(labels, values, color="#4F46E5")

        ax.set_title(title, fontsize=14, fontweight="bold")
        if unit:
            ax.set_ylabel(unit)
        plt.tight_layout()

        filename = f"chart_{uuid.uuid4()}.png"
        filepath = output_dir / filename
        plt.savefig(str(filepath), dpi=150, bbox_inches="tight")
        plt.close()

        return str(filepath)
