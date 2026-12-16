from decimal import Decimal

import pytest

from src.accounts.investment_account import AssetType, InvestmentAsset


class TestInvestmentAccountYearlyGrowth:

    @pytest.mark.parametrize(
        "asset_type, quantity, price, expected_growth",
        [
            ("stocks", "10", "1000", "1000"),
            ("bonds", "10", "1000", "400"),
            ("etf", "10", "1000", "700"),
            ("stocks", "5", "500", "250"),
            ("bonds", "2", "500", "40"),
            ("etf", "1", "100", "7"),
        ],
    )
    def test_single_asset_growth(
        self,
        investment_account,
        growth_rates,
        asset_type,
        quantity,
        price,
        expected_growth,
    ):
        asset = InvestmentAsset(
            name="Test asset",
            type=AssetType(asset_type),
            quantity=Decimal(quantity),
            current_price=Decimal(price),
        )

        investment_account.transfer_to_investment(asset.get_value())
        investment_account.buy_asset(asset)

        assert investment_account.project_yearly_growth(growth_rates) == Decimal(expected_growth)

    def test_multiple_assets_growth(
        self,
        investment_account,
        growth_rates,
    ):
        assets = [
            InvestmentAsset(
                name="Stocks",
                type=AssetType("stocks"),
                quantity=Decimal("10"),
                current_price=Decimal("3000"),
            ),
            InvestmentAsset(
                name="Bonds",
                type=AssetType("bonds"),
                quantity=Decimal("20"),
                current_price=Decimal("1000"),
            ),
            InvestmentAsset(
                name="ETF",
                type=AssetType("etf"),
                quantity=Decimal("10"),
                current_price=Decimal("5000"),
            ),
        ]

        investment_account.transfer_to_investment(Decimal("100000"))

        for asset in assets:
            investment_account.buy_asset(asset)

        assert investment_account.total_portfolio_value == Decimal("100000")

        assert investment_account.project_yearly_growth(growth_rates) == Decimal("7300")

        assert investment_account.project_portfolio_value_in_year(growth_rates) == Decimal("107300")

    def test_empty_portfolio(self, investment_account, growth_rates):
        assert investment_account.project_yearly_growth(growth_rates) == Decimal("0")

    def test_missing_growth_rate(self, investment_account, growth_rates, monkeypatch):
        asset = InvestmentAsset(
            name="Stocks",
            type=AssetType("stocks"),
            quantity=Decimal("10"),
            current_price=Decimal("1000"),
        )

        investment_account.transfer_to_investment(Decimal("10000"))
        investment_account.buy_asset(asset)

        monkeypatch.delitem(
            growth_rates,
            "stocks",
        )

        with pytest.raises(ValueError):
            investment_account.project_yearly_growth(growth_rates)

    @pytest.mark.parametrize(
        "rate, expected_growth",
        [
            ("0", "0"),
            ("10", "1000"),
            ("2.5", "250"),
            ("-5", "-500"),
        ],
    )
    def test_different_growth_rates(
        self,
        investment_account,
        rate,
        expected_growth,
    ):
        asset = InvestmentAsset(
            name="Stocks",
            type=AssetType("stocks"),
            quantity=Decimal("10"),
            current_price=Decimal("1000"),
        )

        investment_account.transfer_to_investment(Decimal("10000"))
        investment_account.buy_asset(asset)

        assert investment_account.project_yearly_growth({"stocks": Decimal(rate)}) == Decimal(expected_growth)
