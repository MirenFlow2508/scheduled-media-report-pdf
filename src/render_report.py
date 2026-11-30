"""Runnable dry run for the monthly media report."""

from report_service import MediaSnapshot, render_markdown


def main() -> None:
    snapshot = MediaSnapshot("2026-10", 12, 12, 12)
    print(render_markdown(snapshot))
    print("Cron target: https://reports.example.test/monthly")


if __name__ == "__main__":
    main()
