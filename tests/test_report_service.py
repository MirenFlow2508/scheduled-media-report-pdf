from report_service import MediaSnapshot, render_markdown


def test_complete_snapshot_is_publishable_and_report_records_decision() -> None:
    snapshot = MediaSnapshot("2026-10", 3, 3, 3)

    assert snapshot.publishable is True
    report = render_markdown(snapshot)
    assert "Decision: **publishable**" in report
    assert "Processing jobs completed: 3" in report


def test_missing_delivery_holds_the_report() -> None:
    snapshot = MediaSnapshot("2026-10", 3, 3, 2)

    assert snapshot.publishable is False
    assert "Decision: **hold**" in render_markdown(snapshot)
