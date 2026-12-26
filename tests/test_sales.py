import numpy as np
import pandas as pd
import pytest

from sales import features, ledger, model, panel, run, sample, stock


@pytest.fixture(scope="module")
def shop():
    sales, audit = ledger.clean(sample.make())
    return sales, audit, panel.daily(sales, panel.choose_items(sales, pd.Timestamp("2030-06-01")))


def test_returns_and_postage_are_left_out(shop):
    _, audit, units = shop
    assert audit["cancellation_lines"] == 1 and audit["non_merchandise_lines"] == 1
    assert audit["kept"] == audit["lines"] - 2 and (units.min() >= 0).all()


def test_closed_day_is_zero_and_listed(shop):
    sales, _, units = shop
    saturday = pd.Timestamp("2030-01-05")
    assert saturday in panel.closed_days(sales) and (units.loc[saturday] == 0).all()


def test_new_item_is_missing_before_its_first_sale(shop):
    _, _, units = shop
    units = units.assign(new=np.nan)
    units.loc["2030-06-20":, "new"] = 3.0
    fitted = model.fit(features.training_table(units, "2030-06-01"))
    p = model.predict(fitted, units, "2030-06-22").query("item == 'new'")
    assert len(p) == 7 and p[model.METHODS].notna().all().all() and (p[model.METHODS] >= 0).all().all()


def test_future_sales_never_change_a_forecast(shop):
    sales, _, units = shop
    origin = pd.Timestamp("2030-05-05")
    changed = units.copy()
    changed.loc[origin + pd.Timedelta(days=1):] = 9999
    pd.testing.assert_frame_equal(features.build(units, origin), features.build(changed, origin))
    pd.testing.assert_frame_equal(features.training_table(units, "2030-05-06"),
                                  features.training_table(changed, "2030-05-06"))
    later = sales.assign(Quantity=sales["Quantity"].where(sales["day"] < origin, 10**6))
    assert panel.choose_items(sales, origin) == panel.choose_items(later, origin)


def test_no_sales_last_week_and_undefined_wape(shop):
    _, _, units = shop
    quiet = units.copy()
    quiet.loc["2030-05-06":"2030-05-12"] = 0
    fitted = model.fit(features.training_table(units, "2030-05-01"))
    assert (model.predict(fitted, quiet, "2030-05-12")["last week"] == 0).all()
    assert run.metrics(pd.Series([0.0, 0.0]), pd.Series([1.0, 0.0]))["wape"] is None


def test_order_quantity():
    assert stock.order(120, on_hand=70, incoming=10, safety=15) == 55
    assert stock.order(5, on_hand=500, incoming=0, safety=10) == 0
    with pytest.raises(ValueError):
        stock.order(5, on_hand=-1, incoming=0, safety=0)


def test_incomplete_weeks_are_dropped():
    weeks = panel.complete_weeks(pd.Timestamp("2011-11-02"), pd.Timestamp("2011-12-09"))
    assert [str(w.date()) for w in weeks] == ["2011-11-07", "2011-11-14", "2011-11-21", "2011-11-28"]


def test_backtest_weeks_do_not_overlap():
    _, r = run.run(sample.make())
    assert max(r["validation_weeks"]) < min(r["test_weeks"]) and set(r["test"]) == set(model.METHODS)
