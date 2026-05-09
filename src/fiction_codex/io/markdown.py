def chapter_front_matter(chapter_number: int, volume_number: int) -> str:
    return (
        "---\n"
        f"chapter: {chapter_number}\n"
        f"volume: {volume_number}\n"
        "status: draft\n"
        "---\n\n"
    )
