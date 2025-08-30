import os
import pandas as pd
import streamlit as st
from openai import OpenAI
from openai.types.chat import ChatCompletionSystemMessageParam, ChatCompletionUserMessageParam, \
    ChatCompletionAssistantMessageParam
from dotenv import load_dotenv
from typing import List, Dict, Union

# 加载环境变量
load_dotenv()

# 定义消息类型
MessageParam = Union[
    ChatCompletionSystemMessageParam,
    ChatCompletionUserMessageParam,
    ChatCompletionAssistantMessageParam
]


# 初始化DeepSeek客户端
def get_deepseek_client():
    """初始化DeepSeek客户端"""
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        st.error("未找到DeepSeek API密钥，请在.env文件中配置DEEPSEEK_API_KEY")
        return None

    try:
        client = OpenAI(
            api_key=api_key,
            base_url="https://api.deepseek.com"  # DeepSeek的API基础URL
        )
        return client
    except Exception as e:
        st.error(f"初始化DeepSeek客户端失败: {e}")
        return None


# 将字典消息转换为正确的消息参数类型
def convert_messages(messages: List[Dict[str, str]]) -> List[MessageParam]:
    """将字典消息转换为正确的OpenAI消息参数类型"""
    converted_messages = []

    for msg in messages:
        role = msg["role"]
        content = msg["content"]

        if role == "system":
            converted_messages.append(ChatCompletionSystemMessageParam(role="system", content=content))
        elif role == "user":
            converted_messages.append(ChatCompletionUserMessageParam(role="user", content=content))
        elif role == "assistant":
            converted_messages.append(ChatCompletionAssistantMessageParam(role="assistant", content=content))

    return converted_messages


# CSV数据分析函数
def analyze_csv_with_ai(csv_path: str, analysis_type: str = "general") -> str:
    """
    使用DeepSeek AI分析CSV文件

    参数:
        csv_path: CSV文件路径
        analysis_type: 分析类型，可选值:
            - "general": 总体分析
            - "salary": 薪资分析
            - "industry": 行业分析
            - "education": 学历要求分析

    返回:
        str: AI分析结果文本
    """
    client = get_deepseek_client()
    if not client:
        return "无法初始化AI客户端，请检查API密钥配置。"

    try:
        # 读取CSV文件
        df = pd.read_csv(csv_path)

        # 构建分析提示词
        prompt = build_analysis_prompt(df, analysis_type)

        # 构建符合类型要求的消息
        messages = convert_messages([
            {
                "role": "system",
                "content": "你是一名资深招聘（校招）市场数据分析师，擅长分析招聘（校招）数据并且能够为用户和求职者提供必要的帮助。"
                           "请提供专业、详细、丰富的数据分析。"
                           "在输出您的分析内容时，请适当地运用一些表情包并增加可读性。"
                           "如果有必要，可以结合网上现有的数据进行综合分析，增加文本丰富度。"
                           "可以在文本中适当地添加较为诙谐的用语。"
                           "请在最后结尾提供总结性的建议和积极向上的鼓励用语。"
                           "请注意，这次对话是单次的提问和回答，只会进行一次，不会继续提问，所以请一次性回答详尽（请你不要在结尾发出继续提问邀请）。"
            },
            {
                "role": "user",
                "content": prompt
            }
        ])

        # 调用DeepSeek API
        response = client.chat.completions.create(
            model="deepseek-chat",  # 使用deepseek-chat模型
            messages=messages,
            temperature=0.3,  # 较低的温度值使输出更确定性
            max_tokens=2000
        )

        return response.choices[0].message.content

    except Exception as e:
        st.error(f"分析CSV文件时出错: {e}")
        return f"分析失败: {str(e)}"


def build_analysis_prompt(df: pd.DataFrame, analysis_type: str) -> str:
    """构建分析提示词"""
    # 数据集基本信息
    row_count = len(df)
    columns = df.columns.tolist()
    sample_data = df.head(3).to_dict('records')

    # 根据分析类型构建不同的提示词
    analysis_focus = {
        "salary": """
        请重点关注：
        1. 薪资范围的分布情况
        2. 不同城市的薪资水平对比  
        3. 不同行业的薪资差异
        4. 学历对薪资的影响
        5. 经验要求与薪资的关系
        """,
        "education": """
        请重点关注：
        1. 学历要求的总体分布
        2. 不同行业的学历要求差异
        3. 学历与薪资的关系
        4. 高端职位的学历要求特点
        5. 学历要求的地域差异
        """,
        "general": """
        请从以下角度进行全面分析：
        1. 数据概览和基本信息
        2. 薪资水平分析
        3. 行业分布特点  
        4. 学历要求情况
        5. 地区分布特征
        6. 就业市场趋势洞察
        7. 给求职者的建议
        """
    }

    prompt = f"""
    请分析以下招聘数据集：

    数据集信息：
    - 总行数：{row_count}
    - 包含列：{columns}
    - 数据样例：{sample_data}

    {analysis_focus.get(analysis_type, analysis_focus['general'])}

    请基于以上数据提供专业的分析报告。
    """

    return prompt


# 在侧边栏添加CSV分析选项
def add_ai_analysis_to_sidebar():
    """在侧边栏添加AI分析选项"""
    with st.sidebar:
        st.markdown("---")
        st.subheader("🤖 AI智能分析  DeepSeek-V3.1已接入")

        if 'processed_df' in st.session_state and not st.session_state.processed_df.empty:
            analysis_type = st.selectbox(
                "选择分析类型",
                ["总体分析", "薪资分析", "学历要求分析"],
                help="选择您希望AI进行的分析类型",
                key="ai_analysis_type"
            )

            if st.button("运行AI分析", key="run_ai_analysis", use_container_width=True):
                with st.spinner("AI正在分析数据，这可能需要一些时间，请稍候..."):
                    # 保存当前数据到临时CSV
                    temp_csv = "data/processed/temp_analysis.csv"
                    os.makedirs("data/processed", exist_ok=True)
                    st.session_state.processed_df.to_csv(temp_csv, index=False, encoding='utf-8-sig')

                    # 映射中文类型到英文标识
                    type_mapping = {
                        "总体分析": "general",
                        "薪资分析": "salary",
                        "学历要求分析": "education"
                    }

                    # 执行分析
                    analysis_result = analyze_csv_with_ai(
                        temp_csv,
                        type_mapping[analysis_type]
                    )

                    if analysis_result and not analysis_result.startswith("分析失败"):
                        st.session_state.analysis_result = analysis_result
                        st.success("分析完成！请向下滑动此栏获取信息:seedling:")
                    else:
                        st.error("分析失败，请检查配置或重试。")

            # 显示分析结果
            if 'analysis_result' in st.session_state:
                st.markdown("---")
                st.subheader("📊 AI分析结果")
                st.write(st.session_state.analysis_result)

        else:
            st.info("请先获取数据以启用AI分析功能")


# 在主应用中集成
def integrate_ai_features():
    """集成AI功能到主应用"""
    # 添加侧边栏分析选项
    add_ai_analysis_to_sidebar()
