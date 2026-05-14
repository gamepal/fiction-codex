from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class TaskPaths:
    root: Path
    state_dir: Path
    documents_dir: Path
    research_dir: Path
    tracking_dir: Path
    chapters_dir: Path
    quality_dir: Path
    assembly_dir: Path
    logs_dir: Path

    @classmethod
    def from_root(cls, root: Path) -> "TaskPaths":
        return cls(
            root=root,
            state_dir=root / "state",
            documents_dir=root / "documents",
            research_dir=root / "research",
            tracking_dir=root / "tracking",
            chapters_dir=root / "chapters",
            quality_dir=root / "quality",
            assembly_dir=root / "assembly",
            logs_dir=root / "logs",
        )

    def ensure_dirs(self) -> None:
        for path in (
            self.root,
            self.state_dir,
            self.documents_dir,
            self.research_dir,
            self.tracking_dir,
            self.chapters_dir,
            self.quality_dir,
            self.assembly_dir,
            self.logs_dir,
        ):
            path.mkdir(parents=True, exist_ok=True)

    @property
    def config_path(self) -> Path:
        return self.root / "config.json"

    @property
    def pipeline_state_path(self) -> Path:
        return self.state_dir / "pipeline_state.json"

    @property
    def completed_chapters_path(self) -> Path:
        return self.state_dir / "completed_chapters.json"

    @property
    def batch_state_path(self) -> Path:
        return self.state_dir / "batch_state.json"

    @property
    def original_source_path(self) -> Path:
        return self.research_dir / "source.original.txt"

    @property
    def cleaned_source_path(self) -> Path:
        return self.research_dir / "source.cleaned.txt"

    @property
    def source_index_path(self) -> Path:
        return self.research_dir / "source_index.json"

    @property
    def rhythm_log_path(self) -> Path:
        return self.tracking_dir / "rhythm_log.json"

    @property
    def foreshadowing_deps_path(self) -> Path:
        return self.tracking_dir / "foreshadowing_deps.json"

    @property
    def final_text_path(self) -> Path:
        return self.root / "novel_final.txt"

    def chapter_path(self, chapter_number: int) -> Path:
        return self.chapters_dir / f"chapter_{chapter_number:03d}.txt"

    def handoff_path(self, batch_number: int) -> Path:
        return self.documents_dir / f"handoff_batch_{batch_number:03d}.md"
