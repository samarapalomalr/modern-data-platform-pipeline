import sys
import os

# Adiciona a raiz do projeto ao sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../")))

import pandas as pd
import pytest
from processing.transform_data import calculate_ticket_average, calculate_delivery_time, calculate_product_sales

# --- Dados de teste ---
orders_sample = pd.DataFrame({
    "order_id": [1, 2, 3],
    "order_purchase_timestamp": pd.to_datetime(["2023-01-01", "2023-01-02", "2023-01-03"]),
    "order_delivered_customer_date": pd.to_datetime(["2023-01-05", "2023-01-06", "2023-01-07"]),
    "customer_id": ["c1", "c2", "c3"]
})

order_items_sample = pd.DataFrame({
    "order_id": [1, 2, 3],
    "product_id": ["p1", "p2", "p3"],
    "price": [100, 200, 300],
    "freight_value": [10, 20, 30]
})

# --- Testes unitários ---
def test_calculate_ticket_average():
    result = calculate_ticket_average(order_items_sample)
    expected = pd.Series([110, 220, 330], index=[0, 1, 2])
    pd.testing.assert_series_equal(result.reset_index(drop=True), expected, check_names=False)

def test_calculate_delivery_time():
    result = calculate_delivery_time(orders_sample)
    expected = pd.Series([4, 4, 4], index=[0, 1, 2])
    pd.testing.assert_series_equal(result.reset_index(drop=True), expected, check_names=False)

def test_calculate_product_sales():
    result = calculate_product_sales(order_items_sample)
    expected = pd.DataFrame({
        "product_id": ["p1", "p2", "p3"],
        "total_sales": [110, 220, 330]
    })
    pd.testing.assert_frame_equal(result.reset_index(drop=True), expected)


