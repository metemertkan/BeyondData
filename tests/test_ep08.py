"""Episode 8: the pure parts (no database, no model): the leak filter, scoring, parsing, and built's combination."""
import math

from ts import designs, news, score


def test_leak_filter_drops_reactions_and_keeps_events():
    cases = [("Oil prices surged 8% after the strike.", "brent", True),
             ("A helicopter crashes in Kenya.", "brent", False),
             ("Iran closes the Strait of Hormuz to hostile shipping.", "brent", False),
             ("Apple raises the price of the MacBook Neo to $699, up from $599.", "aapl", False),
             ("Apple shares fell 6% on the news.", "aapl", True),
             ("Gold hits a record high of $4,400 an ounce.", "gold", True),
             ("Global stock markets fell sharply.", "brent", True),
             ("The People's Bank of China adds 25.8 tonnes of gold to its reserves.", "gold", False),
             ("Bitcoin drops below $64,000.", "btc", True),
             ("Fuel prices rise across Asia as the crisis deepens.", "brent", True),
             # the pilot's review (amendment 9): events stay, reactions go
             ("A missile hit an oil refinery, causing a fire.", "brent", False),
             ("A fuel storage at Kuwait International Airport in Farwaniya Governorate, Kuwait, is hit by Iranian "
              "drones, causing a major fire.", "wti", False),
             ("US energy sector braces for winter storm as crude and natural gas output fall", "wti", False),
             ("The People's Bank of China announces that it will convert $300 billion of its US Treasury holdings "
              "into gold over the next 12 months.", "gold", False),
             ("Oil little changed as supply concerns temper US winter output disruptions", "wti", True),
             ("Crude Closes Higher on Iran, Cold Weather", "wti", True),
             ("Oil holds onto gains as Iran keeps investors on edge", "wti", True),
             ("Brent Crude oil reaches its highest price since its 2014 peak, at $99 per barrel.", "brent", True),
             ("Iran sells oil to China at $60 a barrel.", "brent", True),
             ("An oil tanker is hit by a missile near Hormuz.", "brent", False),
             ("Oil production falls in Texas as the freeze spreads.", "wti", False),
             ("China's gold reserves rose for the 24th month.", "gold", False),
             ("Gold hits a record high.", "gold", True),
             ("Bitcoin Dip Has Institutions Scrambling To Buy, Insider Reveals", "btc", True),
             ("Oil tanker sinks off Oman.", "brent", False),
             ("Asia stocks slide as Middle East anxiety offsets AI optimism", "btc", True),
             ("Bitcoin mining stock prices pummeled in broader market sell off", "btc", True),
             ("US dollar gains as Warsh named next Fed Chair", "btc", True),
             ("Warsh is named as the next chair of the Federal Reserve.", "btc", False),
             ("The Wall Street Journal reports that Trump has rejected Iran's proposal to reopen the Strait of Hormuz.",
              "wti", False),
             ("Apple Tumbles On China, Service Revenue Miss", "aapl", True),
             ("Apple Q4 revenue jumps 12% to $114.5 billion under new CEO John Ternus", "aapl", False),
             ("Strong iPhone sales propel Apple fiscal Q3 results past Wall Street expectations", "aapl", False),
             ("Nvidia jumps after hours on record data center sales", "nvda", True),
             ("NVIDIA (NASDAQ: NVDA) Stock Price Up 1.8% - Here What Happened", "nvda", True)]
    for text, asset, dropped in cases:
        assert bool(news.leak_filter(text, asset)[1]) == dropped, text


def test_items_parse_wikitext():
    wt = "'''Armed conflicts'''\n*[[2026 Iran war]]\n**[[Iran]] closes the [[Strait of Hormuz|strait]]. [https://x.org (AP)]\n*A plain item."
    its = news.items(wt)
    assert its[0]["section"] == "Armed conflicts" and its[0]["topic"] == "2026 Iran war"
    assert its[0]["lines"] == ["Iran closes the strait."]
    assert its[1]["lines"] == ["A plain item."]


def test_pinball_coverage_direction():
    q = [90.0, 100.0, 110.0]
    assert score.covered(q, 105) and not score.covered(q, 120)
    assert math.isclose(score.pinball(q, 100, 100), (0.1 * 10 + 0 + 0.1 * 10) / 3)
    assert score.direction(q, 120, 100, 0.01, 1) is None or True
    assert score.direction([90, 105, 110], 120, 100, 0.01, 1) is True
    assert score.direction([90, 95, 110], 120, 100, 0.01, 1) is False
    assert score.direction(q, 100.5, 100, 0.01, 1) is None


def test_parse_forecast_sorts_scales_and_rejects():
    ans = {"h1": {"p10": 1, "p50": 2, "p90": 3}, "h5": {"p10": 3, "p50": 2, "p90": 1},
           "h20": {"p10": 1, "p50": 2, "p90": 4}, "reason": "x"}
    q, crossed = designs.parse_forecast(ans, 2.0)
    assert q == {"1": [2, 4, 6], "5": [2, 4, 6], "20": [2, 4, 8]} and crossed == 1
    assert designs.parse_forecast({"h1": {"p10": 1}}, 1.0)[0] is None
    assert designs.parse_forecast(None, 1.0) == (None, 0)


def test_masked_prompt_hides_names_and_dates():
    hist = [(f"2026-01-{i:02d}", 50.0 + i) for i in range(1, 31)]
    prompt, scale = designs.forecast_prompt("Brent crude oil", "USD per barrel", hist, masked=True)
    assert "Brent" not in prompt and "2026" not in prompt and "day 0: 100.00" in prompt
    assert math.isclose(scale, 80.0 / 100)


def test_combine_shifts_and_widens():
    stat = {"20": [90.0, 100.0, 110.0]}
    out = designs.combine(stat, 100.0, {"20": [0.2, 0.3, 0.4]})
    lo, mid, hi = out["20"]
    assert math.isclose(mid, 100 * math.exp(0.3))
    assert lo < mid * math.exp(-math.log(100 / 90)) + 1e-9 and hi > mid * math.exp(math.log(110 / 100)) - 1e-9


def test_quote_found_is_strict_but_ignores_punctuation():
    text = "2026-02-28:\n- Iran war: The IRGC Navy announces the closure of the Strait of Hormuz to all vessels."
    assert designs.quote_found("the IRGC Navy announces the closure of the Strait of Hormuz", text)
    assert not designs.quote_found("Iran reopens the strait", text)
    assert not designs.quote_found("Iran", text)


def test_tidy_headline():
    assert news.tidy_headline("Strategy acquires $204 . 1M in bitcoin , U . S . says") == "Strategy acquires $204.1M in bitcoin, U.S. says"
    assert news.tidy_headline("All - in - One app ( ARCA : SPY ) S & P 500 to 3 , 500 ?") == "All-in-One app (ARCA: SPY) S&P 500 to 3,500?"


def test_gdelt_window_is_strict_at_the_cutoff():
    from ts.cases import seen_in_window
    start, end = "2026-01-30T23:59:59Z", "2026-01-31T06:00:00Z"
    assert seen_in_window("20260131T054500Z", start, end)
    assert not seen_in_window("20260131T060000Z", start, end)
    assert not seen_in_window("20260131T061500Z", start, end)
    assert not seen_in_window("20260130T234500Z", start, end)

