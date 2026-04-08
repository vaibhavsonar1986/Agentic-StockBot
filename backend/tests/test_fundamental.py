from app.analysis.fundamental import FundamentalAnalyzer


def test_score_strong_fundamentals():
    analyzer = FundamentalAnalyzer()
    data = {
        "pe_ratio": 12,
        "pb_ratio": 2.5,
        "eps": 45,
        "market_cap": 500000000000,
        "debt_to_equity": 20,
        "roe": 0.25,
        "dividend_yield": 0.02,
        "revenue_growth": 0.15,
        "earnings_growth": 0.25,
        "profit_margin": 0.22,
    }
    score = analyzer.score_from_data(data)
    assert score > 70  # strong fundamentals


def test_score_weak_fundamentals():
    analyzer = FundamentalAnalyzer()
    data = {
        "pe_ratio": 80,
        "pb_ratio": 10,
        "eps": 2,
        "market_cap": 5000000000,
        "debt_to_equity": 200,
        "roe": 0.03,
        "dividend_yield": 0,
        "revenue_growth": -0.10,
        "earnings_growth": -0.20,
        "profit_margin": -0.05,
    }
    score = analyzer.score_from_data(data)
    assert score < 30  # weak fundamentals


def test_score_neutral_fundamentals():
    analyzer = FundamentalAnalyzer()
    data = {
        "pe_ratio": 20,
        "debt_to_equity": 50,
        "roe": 0.12,
        "earnings_growth": 0.05,
        "profit_margin": 0.08,
    }
    score = analyzer.score_from_data(data)
    assert 30 <= score <= 70  # middle range


def test_score_handles_none_values():
    analyzer = FundamentalAnalyzer()
    data = {
        "pe_ratio": None,
        "debt_to_equity": None,
        "roe": None,
        "earnings_growth": None,
        "profit_margin": None,
    }
    score = analyzer.score_from_data(data)
    assert 0 <= score <= 100


def test_score_handles_string_details():
    analyzer = FundamentalAnalyzer()
    score = analyzer._score_fundamentals("error string")
    assert score == 50.0
