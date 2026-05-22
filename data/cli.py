"""CLI tool for generating mock PACS report data."""

import json
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional

import click
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

# Import scenarios from generate_mock_reports
from generate_mock_reports import (
    JUNIOR_DOCTORS,
    SENIOR_DOCTORS,
    OMISSION_SCENARIOS,
    CONTRADICTION_SCENARIOS,
    NORMAL_VARIANT_SCENARIOS,
    REPORT_TEMPLATES,
    generate_patient_id,
    generate_report_id,
    generate_revision_time,
    create_report,
)


console = Console()


# Extended scenarios for high_risk mode
HIGH_RISK_SCENARIOS = [
    # High-severity omissions
    {
        "original_desc": "胸CT平扫显示：双肺纹理清晰，双肺未见明显异常密度影。纵隔内未见肿大淋巴结。心脏形态正常。主肺动脉干未见增宽。胸廓骨质未见异常。",
        "original_conclusion": "胸部CT平扫未见明确异常。",
        "missing_finding": "左肺下叶可见一枚空洞性病变，直径约25mm，壁厚不均匀，内壁可见结节状突起",
        "revised_desc": "胸CT平扫显示：左肺下叶可见一枚空洞性病变，直径约25mm，壁厚不均匀，内壁可见结节状突起。余双肺纹理清晰，余双肺未见明显异常密度影。纵隔内未见肿大淋巴结。心脏形态正常。",
        "revised_conclusion": "左肺下叶空洞性病变，建议支气管镜检查除外肺癌。",
        "severity": "critical",
        "category": "omission",
    },
    {
        "original_desc": "颅脑CT平扫显示：脑实质内未见明显异常密度影。脑室系统正常形态，脑池、脑沟未见增宽。中线结构居中。颅骨未见骨折。",
        "original_conclusion": "颅脑CT平扫未见明确异常。",
        "missing_finding": "右侧大脑中动脉M1段可见高密度影填充，管腔增粗",
        "revised_desc": "颅脑CT平扫显示：脑实质内未见明显异常密度影。右侧大脑中动脉M1段可见高密度影填充，管腔增粗。脑室系统正常形态，脑池、脑沟未见增宽。中线结构居中。颅骨未见骨折。",
        "revised_conclusion": "右侧大脑中动脉血栓形成，请神经内科急会诊。",
        "severity": "critical",
        "category": "omission",
    },
    {
        "original_desc": "腹部CT平扫显示：肝实质内未见异常密度影，肝脏形态正常。胆囊形态正常，壁不增厚。脾脏形态正常。胰腺形态正常，未见异常密度影。双肾形态正常，未见结石或占位。腹膜后未见肿大淋巴结。",
        "original_conclusion": "腹部CT平扫未见明确异常。",
        "missing_finding": "胰腺体部可见一枚类圆形肿块，直径约35mm，边界不清，侵犯脾动脉",
        "revised_desc": "腹部CT平扫显示：胰腺体部可见一枚类圆形肿块，直径约35mm，边界不清，侵犯脾动脉。肝实质内未见异常密度影，肝脏形态正常。胆囊形态正常，壁不增厚。脾脏形态正常。双肾形态正常，未见结石或占位。腹膜后未见肿大淋巴结。",
        "revised_conclusion": "胰腺体部占位，考虑胰腺癌，建议肿瘤科就诊。",
        "severity": "critical",
        "category": "omission",
    },
    # Critical contradictions
    {
        "original_desc": "颅脑CT平扫显示：大脑前动脉ACA分布区可见大片状低密度影，脑组织肿胀，中线结构向右偏移约8mm。侧脑室受压变窄。",
        "original_conclusion": "颅脑CT平扫未见明确异常。",
        "contradiction": "描述明确提到大面积梗死、中线偏移、脑室受压，结论为未见异常",
        "revised_desc": "颅脑CT平扫显示：大脑前动脉ACA分布区可见大片状低密度影，脑组织肿胀，中线结构向右偏移约8mm。侧脑室受压变窄。",
        "revised_conclusion": "左侧大面积脑梗死，请神经内科急会诊。",
        "severity": "critical",
        "category": "contradiction",
    },
    {
        "original_desc": "胸CT平扫显示：双肺可见弥漫性磨玻璃密度影，肺野外带受累，双侧胸腔可见少量积液。纵隔内未见肿大淋巴结。心脏形态正常。",
        "original_conclusion": "胸部CT平扫未见明确异常。",
        "contradiction": "描述提到弥漫性磨玻璃影和胸腔积液，结论为未见异常",
        "revised_desc": "胸CT平扫显示：双肺可见弥漫性磨玻璃密度影，肺野外带受累，双侧胸腔可见少量积液。纵隔内未见肿大淋巴结。心脏形态正常。",
        "revised_conclusion": "双肺弥漫性病变，符合ARDS表现，建议ICU密切监测。",
        "severity": "critical",
        "category": "contradiction",
    },
    # High-severity normal variant
    {
        "original_desc": "颅脑CT平扫显示：松果体可见一类圆形高密度影，边界清楚，直径约12mm，周围可见水肿带。脑室系统正常形态，脑池、脑沟未见增宽。中线结构居中。",
        "original_conclusion": "松果体区肿瘤，建议MRI检查。",
        "variant_explanation": "松果体钙化伴周围水肿仍可能是正常变异，但需排除生殖细胞瘤",
        "revised_desc": "颅脑CT平扫显示：松果体可见一类圆形高密度影，边界清楚，直径约12mm，周围可见水肿带。脑室系统正常形态，脑池、脑沟未见增宽。中线结构居中。",
        "revised_conclusion": "松果体区病变，建议MRI增强进一步评估。",
        "severity": "high",
        "category": "normal_variant",
    },
]


def get_scenarios_for_mode(mode: str) -> List[Dict[str, Any]]:
    """Get scenarios based on mode."""
    if mode == "default":
        return None  # Will use balanced mix
    elif mode == "omission":
        return OMISSION_SCENARIOS
    elif mode == "contradiction":
        return CONTRADICTION_SCENARIOS
    elif mode == "normal_variant":
        return NORMAL_VARIANT_SCENARIOS
    elif mode == "high_risk":
        return HIGH_RISK_SCENARIOS
    else:
        console.print(f"[yellow]Unknown scenario mode: {mode}, using default[/yellow]")
        return None


def generate_reports_by_count(
    count: int,
    scenario_mode: str = "default",
    start_index: int = 1,
) -> tuple:
    """Generate a specific number of reports."""
    reports = []
    review_records = []

    scenario_pool = get_scenarios_for_mode(scenario_mode)

    if scenario_pool is None:
        # Default mode: balanced mix of all scenarios
        all_scenarios = (
            [(s, "omission") for s in OMISSION_SCENARIOS] +
            [(s, "contradiction") for s in CONTRADICTION_SCENARIOS] +
            [(s, "normal_variant") for s in NORMAL_VARIANT_SCENARIOS]
        )
        normal_templates = list(REPORT_TEMPLATES.values())
    else:
        all_scenarios = [(s, scenario_mode) for s in scenario_pool]
        normal_templates = []

    report_counter = start_index

    for i in range(count):
        # Determine if this should be a scenario or normal report
        use_scenario = random.random() < 0.7 and len(all_scenarios) > 0
        use_normal = not use_scenario or len(normal_templates) == 0

        if use_scenario and not use_normal:
            # Pick a random scenario
            scenario, category = random.choice(all_scenarios)
            junior_doctor = random.choice(JUNIOR_DOCTORS)
            patient_id = generate_patient_id(report_counter)
            report_id = generate_report_id(report_counter)
            report_time = datetime.now() - timedelta(days=random.randint(1, 90))

            # Determine modality from description
            if "颅脑" in scenario["original_desc"]:
                template = {"modality": "CT", "description": "", "conclusion": ""}
            elif "胸" in scenario["original_desc"]:
                template = {"modality": "CT", "description": "", "conclusion": ""}
            elif "腹部" in scenario["original_desc"]:
                template = {"modality": "CT", "description": "", "conclusion": ""}
            elif "腰椎" in scenario["original_desc"]:
                template = {"modality": "MR", "description": "", "conclusion": ""}
            else:
                template = {"modality": "CT", "description": "", "conclusion": ""}

            # Create original junior report
            original_report = create_report(
                template, junior_doctor, report_id, patient_id, report_time, scenario, is_revised=False
            )
            original_report["status"] = "pending"
            original_report["category"] = category
            original_report["severity"] = scenario["severity"]
            reports.append(original_report)

            # Create revised senior report
            revised_report = create_report(
                template, junior_doctor, report_id, patient_id, report_time, scenario, is_revised=True
            )
            revised_report["status"] = "adopted"
            reports.append(revised_report)

            # Create review record
            senior_doctor = random.choice(SENIOR_DOCTORS)
            review_record = {
                "session_id": f"REV{report_counter:05d}",
                "report_id": report_id,
                "reviewer_id": senior_doctor["doctor_id"],
                "reviewer_name": senior_doctor["name"],
                "created_at": generate_revision_time(report_time).isoformat(),
                "decision": "adopted",
                "findings": [{
                    "type": category,
                    "severity": scenario["severity"],
                    "description": scenario.get("missing_finding") or scenario.get("contradiction") or scenario.get("variant_explanation", ""),
                }]
            }
            review_records.append(review_record)
            report_counter += 1

        else:
            # Generate normal report
            template = random.choice(normal_templates)
            junior_doctor = random.choice(JUNIOR_DOCTORS)
            patient_id = generate_patient_id(report_counter)
            report_id = generate_report_id(report_counter)
            report_time = datetime.now() - timedelta(days=random.randint(1, 90))

            report = create_report(template, junior_doctor, report_id, patient_id, report_time, scenario=None, is_revised=False)
            report["status"] = "adopted"
            report["category"] = "normal"
            report["severity"] = "none"
            reports.append(report)
            report_counter += 1

    random.shuffle(reports)
    return reports, review_records


@click.group()
def cli():
    """PACS Report Mock Data Generator CLI."""
    pass


@cli.command("generate")
@click.option("--count", "-c", default=100, help="Number of reports to generate")
@click.option("--scenario", "-s", default="default",
              type=click.Choice(["default", "omission", "contradiction", "normal_variant", "high_risk"]),
              help="Scenario type to generate")
@click.option("--output", "-o", default="data", help="Output directory")
@click.option("--append", "-a", is_flag=True, help="Append to existing data instead of replacing")
def generate(count: int, scenario: str, output: str, append: bool):
    """Generate mock PACS report data."""
    output_path = Path(output)
    output_path.mkdir(parents=True, exist_ok=True)

    console.print(f"[bold cyan]Generating {count} mock reports...[/bold cyan]")
    console.print(f"Scenario mode: [yellow]{scenario}[/yellow]")
    console.print(f"Output directory: [yellow]{output}[/yellow]")

    reports_path = output_path / "mock_reports.json"
    reviews_path = output_path / "mock_review_records.json"
    doctors_path = output_path / "mock_doctors.json"

    existing_reports = []
    existing_reviews = []
    start_index = 1

    if append and reports_path.exists():
        console.print("[cyan]Appending to existing data...[/cyan]")
        try:
            with open(reports_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                existing_reports = data.get("reports", [])
                if existing_reports:
                    # Find the highest report number
                    max_id = 0
                    for r in existing_reports:
                        try:
                            num = int(r["report_id"][3:])
                            if num > max_id:
                                max_id = num
                        except:
                            pass
                    start_index = max_id + 1
        except json.JSONDecodeError:
            console.print("[yellow]Warning: Could not read existing reports file, starting fresh[/yellow]")

        try:
            with open(reviews_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                existing_reviews = data.get("reviews", [])
        except json.JSONDecodeError:
            console.print("[yellow]Warning: Could not read existing reviews file[/yellow]")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Generating reports...", total=None)

        new_reports, new_reviews = generate_reports_by_count(count, scenario, start_index)

        all_reports = existing_reports + new_reports
        all_reviews = existing_reviews + new_reviews

        # Count by category
        category_counts = {"omission": 0, "contradiction": 0, "normal_variant": 0, "normal": 0}
        for r in all_reports:
            cat = r.get("category", "normal")
            if cat in category_counts:
                category_counts[cat] += 1

        # Write reports
        reports_data = {
            "reports": all_reports,
            "metadata": {
                "total_reports": len(all_reports),
                "generated_at": datetime.now().isoformat(),
                "junior_doctors": JUNIOR_DOCTORS,
                "senior_doctors": SENIOR_DOCTORS,
                "scenario_summary": category_counts,
            }
        }

        with open(reports_path, "w", encoding="utf-8") as f:
            json.dump(reports_data, f, ensure_ascii=False, indent=2)

        progress.update(task, description="Writing reviews...")

        # Write reviews
        reviews_data = {
            "reviews": all_reviews,
            "metadata": {
                "total_reviews": len(all_reviews),
                "generated_at": datetime.now().isoformat(),
            }
        }

        with open(reviews_path, "w", encoding="utf-8") as f:
            json.dump(reviews_data, f, ensure_ascii=False, indent=2)

        progress.update(task, description="Writing doctors...")

        # Write doctors
        doctors_data = {
            "junior_doctors": JUNIOR_DOCTORS,
            "senior_doctors": SENIOR_DOCTORS,
        }

        with open(doctors_path, "w", encoding="utf-8") as f:
            json.dump(doctors_data, f, ensure_ascii=False, indent=2)

        progress.update(task, description="Done!")

    console.print()
    console.print(f"[bold green]Successfully generated {len(new_reports)} new reports[/bold green]")
    console.print(f"[bold]Total reports: {len(all_reports)}[/bold]")
    console.print(f"[bold]Total reviews: {len(all_reviews)}[/bold]")
    console.print()
    console.print("[bold]Output files:[/bold]")
    console.print(f"  - {reports_path}")
    console.print(f"  - {reviews_path}")
    console.print(f"  - {doctors_path}")
    console.print()
    console.print("[bold]Category summary:[/bold]")
    for cat, cnt in category_counts.items():
        console.print(f"  - {cat}: {cnt}")


@cli.command("info")
def info():
    """Show information about available scenarios."""
    console.print("[bold]Available scenario types:[/bold]\n")

    scenarios = [
        ("default", "Balanced mix of all scenarios", len(OMISSION_SCENARIOS) + len(CONTRADICTION_SCENARIOS) + len(NORMAL_VARIANT_SCENARIOS)),
        ("omission", "Missing findings in reports", len(OMISSION_SCENARIOS)),
        ("contradiction", "Description and conclusion mismatch", len(CONTRADICTION_SCENARIOS)),
        ("normal_variant", "Normal variant misreported as abnormal", len(NORMAL_VARIANT_SCENARIOS)),
        ("high_risk", "High-severity critical cases", len(HIGH_RISK_SCENARIOS)),
    ]

    for name, desc, count in scenarios:
        console.print(f"  [cyan]{name}[/cyan]: {desc} ({count} templates)")


if __name__ == "__main__":
    cli()