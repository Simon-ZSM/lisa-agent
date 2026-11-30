from datetime import date

from agent import db, facts
from agent.sources import alipay

HEADER_NOTES = "支付宝交易明细\n起始时间：[2026-11-01 00:00:00]\n----------------------\n"
CSV = HEADER_NOTES + (
    "交易时间,交易分类,交易对方,对方账号,商品说明,收/支,金额,收/付款方式,交易状态,交易订单号,商家订单号,备注\n"
    "2026-11-29 08:12:01,餐饮美食,便利店,,早餐,支出,18.50,余额宝,交易成功,A001,,\n"
    "2026-11-29 19:40:00,日用百货,某电器店,,吸尘器,支出,1299.00,信用卡,交易成功,A002,,\n"
    "2026-11-29 20:00:00,餐饮美食,外卖,,晚餐,支出,45.00,余额宝,交易关闭,A003,,\n"
    "2026-11-28 12:00:00,转账红包,朋友,,红包,收入,200.00,余额,交易成功,A004,,\n"
    "2026-11-25 12:00:00,餐饮美食,食堂,,午餐,支出,30.00,余额,交易成功,A005,,\n"
    "----------------------\n共 5 笔记录\n"
)


def test_parse_gbk_and_skip_closed():
    rows = alipay.parse(CSV.encode("gb18030"))
    assert [r["id"] for r in rows] == ["alipay:A001", "alipay:A002", "alipay:A004", "alipay:A005"]
    assert rows[1]["amount"] == 1299.0 and rows[1]["direction"] == "expense"
    assert rows[2]["direction"] == "income"


def test_parse_utf8_amount_with_unit_header():
    raw = CSV.replace(",金额,", ",金额（元）,").encode("utf-8-sig")
    assert len(alipay.parse(raw)) == 4


def test_import_is_idempotent_and_feeds_spending(tmp_path):
    conn = db.connect(tmp_path / "t.db")
    f = tmp_path / "bill.csv"
    f.write_bytes(CSV.encode("gb18030"))
    assert alipay.import_file(conn, f) == 4
    assert alipay.import_file(conn, f) == 0

    sp = facts.spending(conn, date(2026, 11, 30), anomaly_ratio=1.8, big_item=500)
    assert sp["yesterday_total_yuan"] == 1317.5
    assert sp["yesterday_count"] == 2
    assert sp["is_unusual"] is True
    assert sp["big_items"][0]["amount"] == 1299.0
    assert sp["data_up_to"] == "2026-11-29"


def test_spending_none_without_data(tmp_path):
    conn = db.connect(tmp_path / "t.db")
    assert facts.spending(conn, date(2026, 11, 30), 1.8, 500) is None
