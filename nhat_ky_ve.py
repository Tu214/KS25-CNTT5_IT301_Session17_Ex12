"""Hợp nhất nhật ký giao dịch vé từ hai máy chủ FUTA."""


def merge_logs(log_a, log_b):
    """Trộn hai nhật ký đã xếp theo thời điểm; cùng thời điểm thì bản ghi máy chủ A trước; bỏ bản ghi trùng mã giao dịch. Trả (list mới, số bản bỏ)."""
    merged = []
    seen_ids = set()
    dropped = 0
    i = 0
    j = 0
    n_a = len(log_a)
    n_b = len(log_b)

    def _push(record):
        nonlocal dropped
        tx_id = record[1]
        # Bỏ trùng bằng set thay vì chỉ so phần tử cuối vì hai giao dịch khác mã có thể trùng thời điểm.
        if tx_id in seen_ids:
            dropped += 1
            return
        seen_ids.add(tx_id)
        merged.append(record)

    while i < n_a and j < n_b:
        # Dùng <= để ưu tiên máy chủ A trước khi hai bản ghi có cùng thời điểm.
        if log_a[i][0] <= log_b[j][0]:
            _push(log_a[i])
            i += 1
        else:
            _push(log_b[j])
            j += 1

    while i < n_a:
        _push(log_a[i])
        i += 1

    while j < n_b:
        _push(log_b[j])
        j += 1

    return merged, dropped


def valid_tickets(log):
    """Duyệt nhật ký đã hợp nhất; trả (list mã vé còn hiệu lực theo thứ tự bán, list cảnh báo)."""
    active_tickets = []
    active_set = set()
    warnings = []

    for timestamp, tx_id, kind, ticket_id in log:
        if kind == "bán":
            if ticket_id in active_set:
                warnings.append(f"{timestamp} {tx_id}: vé {ticket_id} đã bán")
            else:
                active_set.add(ticket_id)
                active_tickets.append(ticket_id)
        elif kind == "hủy":
            if ticket_id not in active_set:
                warnings.append(f"{timestamp} {tx_id}: hủy vé {ticket_id} chưa bán")
            else:
                active_set.remove(ticket_id)
                active_tickets.remove(ticket_id)
        else:
            warnings.append(f"{timestamp} {tx_id}: loại giao dịch lạ {kind}")

    return active_tickets, warnings


def report(log_a, log_b):
    """Các dòng báo cáo cuối ngày."""
    merged, dropped = merge_logs(log_a, log_b)
    active, warnings = valid_tickets(merged)
    lines = [f"Giao dịch: {len(merged)} | Bỏ trùng: {dropped} | Vé còn hiệu lực: {len(active)}"]
    for warning in warnings:
        lines.append(f"Cảnh báo {warning}")
    return lines


if __name__ == "__main__":
    log_a = [("07:00:05", "G01", "bán", "V101"), ("07:00:09", "G02", "bán", "V102"),
             ("07:02:00", "G04", "hủy", "V101"), ("07:05:30", "G06", "hủy", "V109")]
    log_b = [("07:00:05", "G01", "bán", "V101"), ("07:00:09", "G03", "bán", "V103"),
             ("07:02:00", "G04", "hủy", "V101"), ("07:03:10", "G05", "bán", "V102"), ("07:07:00", "G07", "đổi", "V103")]
    merged, dropped = merge_logs(log_a, log_b)
    print("Thứ tự:", ", ".join(r[1] for r in merged), "| bỏ", dropped)
    print("\n".join(report(log_a, log_b)))
    print(report([], []))
