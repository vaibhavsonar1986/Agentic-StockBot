from abc import ABC, abstractmethod


class NotificationAdapter(ABC):
    @abstractmethod
    def send_alert(self, to: str, subject: str, body: str) -> bool:
        ...

    @abstractmethod
    def send_approval_request(self, to: str, trade_data: dict, approve_url: str, reject_url: str) -> bool:
        ...

    @abstractmethod
    def send_confirmation(self, to: str, order_data: dict) -> bool:
        ...

    @abstractmethod
    def send_report(self, to: str, report_data: dict) -> bool:
        ...
