"""Strategy 패턴: 품목 분류별 대여 규칙(기간, 연체료)을 객체로 분리한다."""
from abc import ABC, abstractmethod


class RentalRule(ABC):
    category = ""

    @property
    @abstractmethod
    def period_days(self):
        """대여 가능 일수"""

    @abstractmethod
    def overdue_fee(self, late_days):
        """연체 일수에 대한 연체료"""


class UmbrellaRule(RentalRule):
    category = "우산"
    period_days = 3

    def overdue_fee(self, late_days):
        return late_days * 500


class BatteryRule(RentalRule):
    category = "배터리"
    period_days = 2

    def overdue_fee(self, late_days):
        return late_days * 1000


class NotebookRule(RentalRule):
    category = "노트북"
    period_days = 7

    def overdue_fee(self, late_days):
        return late_days * 2000


def default_rules():
    return {r.category: r for r in (UmbrellaRule(), BatteryRule(), NotebookRule())}
