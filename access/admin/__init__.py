"""
Admin package for Access app.

This package contains admin configurations for Device and Voucher models.
"""

from access.admin.device_admin import DeviceAdmin
from access.admin.voucher_admin import VoucherAdmin

__all__ = ['DeviceAdmin', 'VoucherAdmin']