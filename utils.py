import os
import pandas as pd
import streamlit as st

# 创建必要的目录结构
def setup_directories():
    os.makedirs("data/raw", exist_ok=True)
    os.makedirs("data/processed", exist_ok=True)

# 获取城市名称与编码映射
def get_city_mapping():
    return {
        "全国": "",
        "北京": "北京",
        "上海": "上海",
        "广州": "广州",
        "深圳": "深圳",
        "杭州": "杭州",
        "成都": "成都",
        "武汉": "武汉",
        "南京": "南京",
        "苏州": "苏州",
        "天津": "天津",
        "重庆": "重庆",
        # 添加更多城市...
    }