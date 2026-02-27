"""
Stock Code Mapper Utilities
Maps stock names to codes and vice versa.
"""

import json
import os
from typing import Optional, Dict, List
import difflib

class StockMapper:
    def __init__(self, data_file: str = "../data/stock_list.json"):
        # Use path relative to this file
        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.data_file = os.path.join(base_dir, data_file)
        self.stocks = self._load_data()
        self.name_to_code = {s['name']: s for s in self.stocks}
        self.code_to_name = {s['code']: s for s in self.stocks}
        self.symbol_to_name = {s['symbol']: s for s in self.stocks}

    def _load_data(self) -> List[Dict[str, str]]:
        if not os.path.exists(self.data_file):
            return []
        try:
            with open(self.data_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading stock data: {e}")
            return []

    def get_info_by_name(self, name: str) -> Optional[Dict[str, str]]:
        """Exact match by name."""
        return self.name_to_code.get(name)

    def get_info_by_code(self, code: str) -> Optional[Dict[str, str]]:
        """Exact match by code (e.g., '600519')."""
        return self.code_to_name.get(code)
    
    def get_info_by_symbol(self, symbol: str) -> Optional[Dict[str, str]]:
        """Exact match by symbol (e.g., 'SH600519')."""
        return self.symbol_to_name.get(symbol)

    def fuzzy_search(self, query: str, limit: int = 1) -> List[Dict[str, str]]:
        """Fuzzy search by name."""
        names = list(self.name_to_code.keys())
        matches = difflib.get_close_matches(query, names, n=limit, cutoff=0.6)
        return [self.name_to_code[m] for m in matches]

stock_mapper = StockMapper()
