from decimal import Decimal

from app.services.sarafi_af_rates import parse_sarai_shahzada_rates

SAMPLE_HTML = """
<table class="homeRates exchangeRatesTable mb-4">
  <thead><tr><th>Currency</th><th>Buy</th><th>Sell</th></tr></thead>
  <tbody>
    <tr>
      <td><a href="/exchange-rates/sarai-shahzada/USD-AFN"><b>USD - US Dollar</b></a></td>
      <td><b class="buyRate">64.60</b></td>
      <td><b class="sellRate">64.65</b></td>
    </tr>
    <tr>
      <td><a href="/exchange-rates/sarai-shahzada/EUR-AFN"><b>EUR - Euro</b></a></td>
      <td><b class="buyRate">73.80</b></td>
      <td><b class="sellRate">74.00</b></td>
    </tr>
    <tr>
      <td><a href="/exchange-rates/sarai-shahzada/IRR-AFN"><b>IRR - Iranian Rial <sup>1K</sup></b></a></td>
      <td><b class="buyRate">0.30</b></td>
      <td><b class="sellRate">0.31</b></td>
    </tr>
  </tbody>
</table>
"""


def test_parse_sarai_shahzada_rates() -> None:
    rates = parse_sarai_shahzada_rates(SAMPLE_HTML)
    assert len(rates) == 3
    assert rates[0].code == "USD"
    assert rates[0].buy_rate == Decimal("64.60")
    assert rates[0].sell_rate == Decimal("64.65")
    assert rates[2].code == "IRR"
    assert rates[2].buy_rate == Decimal("0.30")


def test_parse_sarai_shahzada_rates_missing_table() -> None:
    try:
        parse_sarai_shahzada_rates("<html></html>")
        assert False, "expected ValueError"
    except ValueError as exc:
        assert "table not found" in str(exc)


CURRENT_LAYOUT_HTML = """
<table class="table table-hover table-rates align-middle mb-0">
  <thead><tr><th>Currency</th><th class="text-start">Buy</th><th class="text-start">Sell</th></tr></thead>
  <tbody>
    <tr>
      <td><a class="rate-pair" href="https://sarafi.af/en/exchange-rates/sarai-shahzada/USD-AFN">
        <span class="pair-code d-block"> USD/AFN </span><span class="pair-name d-block">US Dollar</span></a></td>
      <td class="text-start rate-value is-buy">66.80</td>
      <td class="text-start rate-value is-sell">66.85</td>
      <td class="text-center rate-time d-none d-sm-table-cell">12:52</td>
      <td class="text-center"><span class="change-pill is-down"> &#9660; 0.22% </span></td>
    </tr>
    <tr>
      <td><a class="rate-pair" href="https://sarafi.af/en/exchange-rates/sarai-shahzada/PKR-AFN">
        <span class="pair-code d-block"> PKR/AFN </span></a></td>
      <td class="text-start rate-value is-buy">1,190.00</td>
      <td class="text-start rate-value is-sell">1,200.00</td>
    </tr>
  </tbody>
</table>
"""


def test_parse_current_sarafi_af_layout() -> None:
    rates = parse_sarai_shahzada_rates(CURRENT_LAYOUT_HTML)
    assert [r.code for r in rates] == ["USD", "PKR"]
    assert rates[0].buy_rate == Decimal("66.80")
    assert rates[0].sell_rate == Decimal("66.85")
    assert rates[1].buy_rate == Decimal("1190.00")
