"""Synthetic test fixtures for automated testing.

NOTE: All data in this module is purely SYNTHETIC and generated exclusively
for unit and integration testing purposes, with clear synthetic markers.
"""

from __future__ import annotations

from typing import Any, Dict, List

import pandas as pd


def get_synthetic_raw_week1_records() -> List[Dict[str, Any]]:
    """Generates synthetic week 1 product records."""
    return [
        {
            "Tên Sản Phẩm": "[SYNTHETIC] Tai nghe Bluetooth True Wireless XYZ-100",
            "Giá bán": "350.000 ₫",
            "Giá gốc": "500.000 ₫",
            "Phần trăm giảm giá": "30%",
            "Link": "https://tiki.vn/tai-nghe-xyz-100-p10001.html?spid=20001",
            "Hình Ảnh": "https://example.com/img1.jpg",
            "Thương Hiệu": "SoundTech",
            "Số lượt đã bán": "1.200",
            "Điểm đánh giá": "4.8",
            "Số lượt review": "150",
            "Tên shop": "SoundTech Official",
            "Điểm shop": "4.9",
            "Tổng đánh giá shop": "5000",
            "Số người theo dõi shop": "12000",
            "Shop chính hãng": "Có",
            "Số ngày shop tham gia": "1200",
            "Danh mục": "Thiết Bị Số - Phụ Kiện Số",
            "Giờ cào": "2026-10-01 10:00:00",
        },
        {
            "Tên Sản Phẩm": "[SYNTHETIC] Chuột không dây văn phòng M-10",
            "Giá bán": "120000",
            "Giá gốc": "150000",
            "Phần trăm giảm giá": "20",
            "Link": "https://tiki.vn/chuot-m10-p10002.html?spid=20002",
            "Hình Ảnh": "https://example.com/img2.jpg",
            "Thương Hiệu": "OfficeGear",
            "Số lượt đã bán": "350",
            "Điểm đánh giá": "4.5",
            "Số lượt review": "45",
            "Tên shop": "Phụ Kiện Số 24h",
            "Điểm shop": "4.2",
            "Tổng đánh giá shop": "800",
            "Số người theo dõi shop": "1500",
            "Shop chính hãng": "Không",
            "Số ngày shop tham gia": "400",
            "Danh mục": "Thiết Bị Số - Phụ Kiện Số",
            "Giờ cào": "2026-10-01 10:05:00",
        },
        {
            "Tên Sản Phẩm": "[SYNTHETIC] Bàn phím cơ RGB K-87",
            "Giá bán": "850.000",
            "Giá gốc": "1.000.000",
            "Phần trăm giảm giá": "15%",
            "Link": "https://tiki.vn/ban-phim-k87-p10003.html?spid=20003",
            "Hình Ảnh": "https://example.com/img3.jpg",
            "Thương Hiệu": "GamingPro",
            "Số lượt đã bán": "500",
            "Điểm đánh giá": "4.9",
            "Số lượt review": "90",
            "Tên shop": "Gaming World",
            "Điểm shop": "4.7",
            "Tổng đánh giá shop": "3200",
            "Số người theo dõi shop": "5000",
            "Shop chính hãng": "Có",
            "Số ngày shop tham gia": "800",
            "Danh mục": "Thiết Bị Số - Phụ Kiện Số",
            "Giờ cào": "2026-10-01 10:10:00",
        },
    ]


def get_synthetic_raw_week2_records() -> List[Dict[str, Any]]:
    """Generates synthetic week 2 product records (with sales and price changes)."""
    return [
        {
            # Normal increase in sales (1200 -> 1350 = +150 delta)
            "Tên Sản Phẩm": "[SYNTHETIC] Tai nghe Bluetooth True Wireless XYZ-100",
            "Giá bán": "330.000 ₫",  # Price dropped from 350k to 330k
            "Giá gốc": "500.000 ₫",
            "Phần trăm giảm giá": "34%",
            "Link": "https://tiki.vn/tai-nghe-xyz-100-p10001.html?spid=20001",
            "Hình Ảnh": "https://example.com/img1.jpg",
            "Thương Hiệu": "SoundTech",
            "Số lượt đã bán": "1.350",
            "Điểm đánh giá": "4.8",
            "Số lượt review": "170",
            "Tên shop": "SoundTech Official",
            "Điểm shop": "4.9",
            "Tổng đánh giá shop": "5200",
            "Số người theo dõi shop": "12500",
            "Shop chính hãng": "Có",
            "Số ngày shop tham gia": "1208",
            "Danh mục": "Thiết Bị Số - Phụ Kiện Số",
            "Giờ cào": "2026-10-09 10:00:00",  # Exactly 8 days later!
        },
        {
            # Negative sales anomaly (350 -> 300 = -50 delta!)
            "Tên Sản Phẩm": "[SYNTHETIC] Chuột không dây văn phòng M-10",
            "Giá bán": "120000",
            "Giá gốc": "150000",
            "Phần trăm giảm giá": "20",
            "Link": "https://tiki.vn/chuot-m10-p10002.html?spid=20002",
            "Hình Ảnh": "https://example.com/img2.jpg",
            "Thương Hiệu": "OfficeGear",
            "Số lượt đã bán": "300",  # Decreased!
            "Điểm đánh giá": "4.5",
            "Số lượt review": "45",
            "Tên shop": "Phụ Kiện Số 24h",
            "Điểm shop": "4.2",
            "Tổng đánh giá shop": "820",
            "Số người theo dõi shop": "1510",
            "Shop chính hãng": "Không",
            "Số ngày shop tham gia": "408",
            "Danh mục": "Thiết Bị Số - Phụ Kiện Số",
            "Giờ cào": "2026-10-09 10:05:00",
        },
        {
            # Extreme price spike (850k -> 2.500.000 = +194% price jump anomaly!)
            "Tên Sản Phẩm": "[SYNTHETIC] Bàn phím cơ RGB K-87",
            "Giá bán": "2.500.000",
            "Giá gốc": "2.500.000",
            "Phần trăm giảm giá": "0%",
            "Link": "https://tiki.vn/ban-phim-k87-p10003.html?spid=20003",
            "Hình Ảnh": "https://example.com/img3.jpg",
            "Thương Hiệu": "GamingPro",
            "Số lượt đã bán": "510",
            "Điểm đánh giá": "4.9",
            "Số lượt review": "92",
            "Tên shop": "Gaming World",
            "Điểm shop": "4.7",
            "Tổng đánh giá shop": "3250",
            "Số người theo dõi shop": "5050",
            "Shop chính hãng": "Có",
            "Số ngày shop tham gia": "808",
            "Danh mục": "Thiết Bị Số - Phụ Kiện Số",
            "Giờ cào": "2026-10-09 10:10:00",
        },
    ]
