from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class TaskPaths:
    root: Path
    documents_dir: Path
    research_dir: Path
    chapters_dir: Path
    quality_dir: Path
    assembly_dir: Path
    logs_dir: Path

    @classmethod
    def from_root(cls, root: Path) -> "TaskPaths":
        return cls(
            root=root,
            documents_dir=root / "documents",
            research_dir=root / "research",
            chapters_dir=root / "chapters",
            quality_dir=root / "quality",
            assembly_dir=root / "assembly",
            logs_dir=root / "logs",
        )

    def ensure_dirs(self) -> None:
        for path in (
            self.root,
            self.documents_dir,
            self.research_dir,
            self.chapters_dir,
            self.quality_dir,
            self.assembly_dir,
            self.logs_dir,
        ):
            path.mkdir(parents=True, exist_ok=True)
