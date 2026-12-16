import json

from src.enums import AuditLevel


class TestAuditLog:
    def test_log(self, audit_log):
        entry = audit_log.log(
            level=AuditLevel.INFO,
            event="transaction_completed",
            message="Success",
        )

        assert len(audit_log.entries) == 1
        assert audit_log.entries[0] == entry

    def test_save_to_file(self, audit_log):
        audit_log.log(
            level=AuditLevel.ERROR,
            event="transaction_failed",
            message="Insufficient funds",
        )

        content = audit_log.file_path.read_text(encoding="utf-8")

        entry = json.loads(content)

        assert entry["level"] == "error"
        assert entry["event"] == "transaction_failed"

    def test_filter(self, audit_log):
        for level in AuditLevel:
            audit_log.log(
                level=level,
                event="test",
                message="Test message",
            )

        entries = audit_log.filter(level=AuditLevel.CRITICAL)

        assert len(entries) == 1
        assert entries[0].level == AuditLevel.CRITICAL

    def test_filter_by_client(self, audit_log):
        for client_id in ["client1", "client2", "client1"]:
            audit_log.log(
                level=AuditLevel.INFO,
                event="test",
                message="Test message",
                client_id=client_id,
            )

        assert len(audit_log.filter(client_id="client1")) == 2

    def test_error_statistics(self, audit_log):
        for level in [
            AuditLevel.INFO,
            AuditLevel.ERROR,
            AuditLevel.ERROR,
            AuditLevel.CRITICAL,
        ]:
            audit_log.log(
                level=level,
                event="test",
                message="Test message",
            )

        statistics = audit_log.get_error_statistics()

        assert statistics["total"] == 3
        assert statistics["by_level"]["error"] == 2
        assert statistics["by_level"]["critical"] == 1
