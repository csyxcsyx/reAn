import os
import time
import pandas as pd
import streamlit as st

def setup_directories():
    """创建必要的目录结构"""
    os.makedirs("data/raw", exist_ok=True)
    os.makedirs("data/processed", exist_ok=True)

def create_progress_bar():
    """创建自定义进度条组件"""
    progress_bar = st.progress(0)
    status_text = st.empty()
    return progress_bar, status_text

def complete_progress(progress_bar, status_text, message):
    """完成进度条并显示最终状态"""
    progress_bar.progress(100)
    status_text.success(message)
    time.sleep(1)
    progress_bar.empty()
    status_text.empty()