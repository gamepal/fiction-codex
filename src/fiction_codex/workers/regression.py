from fiction_codex.io.files import read_json, write_json
from fiction_codex.models.reviews import RegressionReport, ReviewIssue, ReviewStatus
from fiction_codex.paths import TaskPaths


def run_regression(
    task_paths: TaskPaths,
    batch_id: int,
    chapter_numbers: list[int],
) -> RegressionReport:
    state = _read_completed_chapters(task_paths)
    records = {
        record.get("chapter_number"): record
        for record in state.get("chapters", [])
        if isinstance(record.get("chapter_number"), int)
    }

    issues: list[ReviewIssue] = []
    l1_passed = _check_chapter_files(task_paths, chapter_numbers, issues)
    l2_passed = _check_backward_dependencies(chapter_numbers, records, issues)
    l3_passed = _check_state_records(chapter_numbers, records, issues)
    status = ReviewStatus.PASS if not issues else ReviewStatus.FAIL

    report = RegressionReport(
        batch_label=f"batch_{batch_id:03d}",
        status=status,
        passed_checks=_passed_checks(l1_passed, l2_passed, l3_passed),
        failed_checks=issues,
        summary="Regression checks passed." if status == ReviewStatus.PASS else "Regression checks failed.",
        l1_passed=l1_passed,
        l2_passed=l2_passed,
        l3_passed=l3_passed,
    )
    write_json(task_paths.quality_dir / f"regression_batch_{batch_id:03d}.json", report.model_dump(mode="json"))
    return report


def _read_completed_chapters(task_paths: TaskPaths) -> dict:
    if not task_paths.completed_chapters_path.exists():
        return {"chapters": []}
    return read_json(task_paths.completed_chapters_path)


def _check_chapter_files(
    task_paths: TaskPaths,
    chapter_numbers: list[int],
    issues: list[ReviewIssue],
) -> bool:
    passed = True
    for chapter_number in chapter_numbers:
        if not task_paths.chapter_path(chapter_number).exists():
            passed = False
            issues.append(
                ReviewIssue(
                    code="l1-missing-file",
                    message=f"Missing canonical chapter file: chapter_{chapter_number:03d}.txt",
                    severity=ReviewStatus.FAIL,
                    chapter_number=chapter_number,
                    chapter=f"chapter_{chapter_number:03d}",
                )
            )
    return passed


def _check_backward_dependencies(
    chapter_numbers: list[int],
    records: dict[int, dict],
    issues: list[ReviewIssue],
) -> bool:
    passed = True
    for chapter_number in chapter_numbers:
        record = records.get(chapter_number)
        if record is None:
            passed = False
            issues.append(
                ReviewIssue(
                    code="l2-missing-state",
                    message=f"Chapter {chapter_number} dependencies could not be checked because state is missing.",
                    severity=ReviewStatus.FAIL,
                    chapter_number=chapter_number,
                    chapter=f"chapter_{chapter_number:03d}",
                )
            )
            continue
        deps = record.get("deps", [])
        if not isinstance(deps, list):
            passed = False
            issues.append(
                ReviewIssue(
                    code="l2-invalid-deps",
                    message=f"Chapter {chapter_number} has malformed dependency metadata.",
                    severity=ReviewStatus.FAIL,
                    chapter_number=chapter_number,
                    chapter=f"chapter_{chapter_number:03d}",
                )
            )
            continue
        for dep in deps:
            if isinstance(dep, int) and dep >= chapter_number:
                passed = False
                issues.append(
                    ReviewIssue(
                        code="forward-dependency",
                        message=f"Chapter {chapter_number} dependency {dep} does not point backward.",
                        severity=ReviewStatus.FAIL,
                        chapter_number=chapter_number,
                        chapter=f"chapter_{chapter_number:03d}",
                    )
                )
            elif not isinstance(dep, int):
                passed = False
                issues.append(
                    ReviewIssue(
                        code="invalid-dependency",
                        message=f"Chapter {chapter_number} has a non-numeric dependency.",
                        severity=ReviewStatus.FAIL,
                        chapter_number=chapter_number,
                        chapter=f"chapter_{chapter_number:03d}",
                    )
                )
    return passed


def _check_state_records(
    chapter_numbers: list[int],
    records: dict[int, dict],
    issues: list[ReviewIssue],
) -> bool:
    passed = True
    for chapter_number in chapter_numbers:
        if chapter_number not in records:
            passed = False
            issues.append(
                ReviewIssue(
                    code="l3-missing-state",
                    message=f"Chapter {chapter_number} is missing from completed chapter state.",
                    severity=ReviewStatus.FAIL,
                    chapter_number=chapter_number,
                    chapter=f"chapter_{chapter_number:03d}",
                )
            )
    return passed


def _passed_checks(l1_passed: bool, l2_passed: bool, l3_passed: bool) -> list[str]:
    checks = []
    if l1_passed:
        checks.append("L1")
    if l2_passed:
        checks.append("L2")
    if l3_passed:
        checks.append("L3")
    return checks
